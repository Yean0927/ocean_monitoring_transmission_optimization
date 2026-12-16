"""Run eight system ablations and summarize complete-file outcomes."""
from __future__ import annotations

# Paths for the consolidated ocean package.
import os
from pathlib import Path
OCEAN_ROOT = next(p for p in Path(__file__).resolve().parents if (p / '.ocean-root').is_file())
OCEAN_DATA = Path(os.environ.get('OCEAN_DATA_DIR', str(OCEAN_ROOT / 'data'))).expanduser().resolve()
OCEAN_NS3 = Path(os.environ.get('OCEAN_NS3_ROOT', str(OCEAN_ROOT / 'ns-3.42'))).expanduser().resolve()

import argparse, csv, hashlib, json, math, statistics, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from source_records import original_record_counts, split_header
from verify_codec_sources import SOURCE_NOTE

sys.path.insert(0, str(OCEAN_ROOT/'02_file_compression/weak_cpu_docker/code'))
import text_codecs as edge

HERE=Path(__file__).resolve().parent
ROOT=OCEAN_ROOT
NS3=OCEAN_NS3
BINARY=Path(os.environ.get('OCEAN_SYSTEM_BINARY', str(HERE/'runtime/system-ablation-rto-fixed')))
QUIC_LIB_DIR=Path(os.environ.get('OCEAN_SYSTEM_QUIC_LIB_DIR', str(HERE/'runtime/lib')))
VARIANTS=['FULL','WO_PROTOCOL','WO_COMPRESSION','WO_CACHE','BASELINE','ADD_PROTOCOL','ADD_COMPRESSION','ADD_CACHE']
STREAMS=['D1','D2','D3','D4','V1','I1']
PROTOCOLS={0:'QUIC_BBR',1:'TCP_BBR',2:'TCP_CUBIC'}

def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def percentile(values,p):
    if not values:return ''
    v=sorted(values);r=(len(v)-1)*p;i=int(r);return v[i]+(v[min(i+1,len(v)-1)]-v[i])*(r-i)

def count_range(values, unit=''):
    if not values:
        return '—'
    low, high = min(values), max(values)
    return (f'{low:,}' if low == high else f'{low:,}–{high:,}') + unit

def summarize(output):
    summaries=[];by_stream=[];protocol_counts={};cfg=json.loads((args.prepared/'run-config.json').read_text())
    horizon=float(cfg['duration_s'])+float(cfg['drain_s'])
    definitions=json.loads((args.prepared/'files.json').read_text())
    text_sources = {}
    for dataset in edge.discover_datasets(OCEAN_DATA):
        stream = int(dataset.dataset_id[1]) - 1
        text_sources[stream] = split_header(stream, dataset.records)
    records_by_id = original_record_counts(definitions, text_sources)
    d1_sizes, d2_sizes, d3_sizes = (
        [len(row.raw) for row in text_sources[i][1] if row.text.strip()] for i in range(3)
    )
    d4_lines = [row.raw for row in text_sources[3][1][:30]]
    del text_sources
    d4_raw=[len(line) for line in d4_lines if b'adcp_raw_data :' in line]
    d4_pre=[len(line) for line in d4_lines if b'adcp_preprocessing_data :' in line]
    video_sizes={item['raw_path']:item['raw_bytes'] for item in definitions if item['stream']==4}.values()
    def size_summary(values):return f"均值 {statistics.mean(values):,.2f} B；范围 {min(values):,}–{max(values):,} B"
    record_size_display=[
      size_summary(d1_sizes),size_summary(d2_sizes),
      f"均值 {statistics.mean(d3_sizes):,.2f} B；完整行 {min(d3_sizes[:-1]):,}–{max(d3_sizes[:-1]):,} B；末条为 {d3_sizes[-1]} B 截断行",
      f"原始日志行 {statistics.mean(d4_raw):,.0f} B；预处理 JSON 行均值 {statistics.mean(d4_pre):,.2f} B；本轮混合行均值 {statistics.mean([*d4_raw,*d4_pre]):,.2f} B",
      f"按整段压缩；{len(video_sizes)} 个样本原片 {min(video_sizes)/1e6:.2f}–{max(video_sizes)/1e6:.2f} MB/段",
      f"{cfg.get('image_representative_bytes',258715):,} B/张",
    ]
    record_size_display=[
      f"表列原始/UDP {u['record_bytes']:,}/{u['udp_packet_bytes']:,} B；本地 {observed}"
      for u,observed in zip(cfg['user_rate_table'],record_size_display)
    ]
    generated_by_id=Counter()
    chunks_by_id=Counter()
    with (args.prepared/'events.tsv').open(newline='') as event_file:
        for event in csv.DictReader(event_file,delimiter='\t'):
            ident = int(event['id'])
            generated_by_id[ident] += int(event['length'])
            chunks_by_id[ident] += 1
    codec_totals=[]
    count_rows=[]
    text_records = text_chunks = 0
    for index,stream_name in enumerate(STREAMS):
        complete=[item for item in definitions if item['stream']==index and generated_by_id[item['id']]==item['raw_bytes']]
        for item in complete:
            planned = item.get('chunk_count', item['record_count'])
            if chunks_by_id[item['id']] != planned:
                raise ValueError(f"Source chunk count mismatch for file {item['id']}")
        records = [records_by_id[item['id']] for item in complete]
        chunks = [chunks_by_id[item['id']] for item in complete]
        if index < 4:
            text_records += sum(records)
            text_chunks += sum(chunks)
        unit = (' 条', ' 条', ' 条', ' 行', ' 段', ' 张')[index]
        count_rows.append(f'| {stream_name} | {len(complete):,} | {count_range(records, unit)} | '
                          f'{sum(records):,}{unit} | {count_range(chunks)} | {sum(chunks):,} |')
        raw=sum(item['raw_bytes'] for item in complete);encoded=sum(item['encoded_bytes'] for item in complete)
        codec_totals.append(dict(stream=stream_name,complete_files=len(complete),raw_bytes=raw,encoded_bytes=encoded,encoded_over_raw=encoded/raw if raw else 0))
    write(output/'actual-codec-totals.csv',codec_totals)
    for variant in VARIANTS:
        rows=read(output/(variant+'.csv'))
        metrics=json.loads((output/(variant+'.csv.metrics.json')).read_text())
        counts=Counter(PROTOCOLS[int(r['protocol'])] for r in rows if int(r['protocol'])>=0)
        protocol_counts[variant]=dict(counts)
        for stream in range(7):
            group=[r for r in rows if stream==6 or int(r['stream'])==stream]
            generated=sum(int(r['generated_raw_bytes']) for r in group)
            delivered=[r for r in group if r['status']=='delivered']
            lost=[r for r in group if r['status'] in ('source_dropped','cache_evicted')]
            dbytes=sum(int(r['raw_file_bytes']) for r in delivered)
            lbytes=sum(int(r['generated_raw_bytes']) for r in lost)
            pending=generated-dbytes-lbytes
            if pending<0:raise RuntimeError('Negative pending byte accounting')
            latency=[float(r['decoded_s'])-float(r['first_s']) for r in delivered]
            waits=[float(r['tx_start_s'])-float(r['ready_s']) for r in delivered]
            transfers=[float(r['received_s'])-float(r['tx_start_s']) for r in delivered]
            # A delivery-time comparison must retain files rejected or still
            # pending at the common observation horizon. Weight each file by
            # its actually generated original bytes, including partial files.
            restricted_byte_seconds=sum(
                int(r['generated_raw_bytes'])*(
                    (float(r['decoded_s']) if r['status']=='delivered' else horizon)-float(r['first_s'])
                ) for r in group if int(r['generated_raw_bytes'])
            )
            result=dict(variant=variant,stream='ALL' if stream==6 else STREAMS[stream],
                generated_raw_bytes=generated,delivered_raw_equivalent_bytes=dbytes,
                permanently_dropped_raw_equivalent_bytes=lbytes,pending_raw_bytes=pending,
                loss_pct=100*lbytes/generated if generated else 0,
                success_delivery_pct=100*dbytes/generated if generated else 0,
                pending_pct=100*pending/generated if generated else 0,
                not_delivered_pct=100*(generated-dbytes)/generated if generated else 0,
                delivered_files=len(delivered),dropped_files=len(lost),
                restricted_mean_delivery_time_s=restricted_byte_seconds/generated if generated else '',
                success_only_mean_e2e_s=statistics.mean(latency) if latency else '',
                success_only_median_e2e_s=statistics.median(latency) if latency else '',
                success_only_p95_e2e_s=percentile(latency,.95),
                success_only_mean_queue_wait_s=statistics.mean(waits) if waits else '',
                success_only_mean_transport_s=statistics.mean(transfers) if transfers else '')
            if stream==6:result.update(metrics);summaries.append(result)
            else:by_stream.append(result)
    write(output/'summary.csv',summaries);write(output/'by-stream.csv',by_stream)
    (output/'protocol-counts.json').write_text(json.dumps(protocol_counts,indent=2))
    def fmt(x):return '—' if x=='' else f'{x:.2f}'
    lines=['# XGBoost、真实文件压缩和 Priority-MaxF 系统消融','',
      '本组的八种配置共用同一套源事件与链路时序。按设定的总源速率调度各流，单种子结果见下表。',
      '', '| 组别 | 数据成功送达率 | 已确认永久丢失率 | 截止时待完成率 | 全样本受限平均送达时间(s) |',
      '|---|---:|---:|---:|---:|']
    for r in summaries:lines.append(f"| {r['variant']} | {r['success_delivery_pct']:.2f}% | {r['loss_pct']:.2f}% | {r['pending_pct']:.2f}% | {fmt(r['restricted_mean_delivery_time_s'])} |")
    lines += ['', '## 计算公式与统计口径', '',
      f'设文件 $i$ 在源端实际生成的原始字节数为 $g_i$，首字节生成时间为 $a_i$，若 N3 完成完整文件校验与解码，完成时间为 $d_i$。总生成字节 $G=\\sum_i g_i$，实验观察终点 $H={horizon:g}\\,\\mathrm{{s}}$。',
      '', '```text',
      'D = 截止 H 前完成接收、完整性检查和解码的原始等价字节数',
      'L = 截止 H 前被明确拒收或缓存淘汰的原始等价字节数',
      'P = G - D - L',
      '', '数据成功送达率 R_success = D / G × 100%',
      '已确认丢失率 R_loss = L / G × 100%',
      '截止时待完成率 R_pending = P / G × 100%',
      '', 'R_success + R_loss + R_pending = 100%',
      '```',
      '', f'以上比例均按源端实际生成的原始字节数加权；图像和视频以对应的原始文件字节数计。{horizon:g} s 时仍在组装、编码、排队、传输或解码的数据归入 $P$；可通过重传恢复的物理包丢失不计入 $L$。截止后才解码完成的文件仍归入本次的 $P$。',
      '', r'全样本受限平均送达时间：$\bar T_H=\frac{\sum_i g_i\,\tau_i}{G}$，其中 $\tau_i=d_i-a_i$（成功送达），否则 $\tau_i=H-a_i$（截至观察终点仍未送达）。成功项包含组装、编码、排队、网络传输和解码；未送达项的 $H-a_i$ 是统一观察窗口的惩罚值，不表示被丢弃的文件一直在传输，也不是它的实际完成时间。',
      '', f'八组使用相同的源事件与 {horizon:g} s 观察终点，因此同一文件在各组有相同的原始字节权重与首字节时间。主表不使用只对成功文件求均值的耗时；该条件均值会因视频或图片被丢弃而看起来更短。',
    ]
    lines += ['', '## 本轮结果解读', '',
      f"FULL 成功送达率为 {summaries[0]['success_delivery_pct']:.2f}%，WO_CACHE 为 {summaries[3]['success_delivery_pct']:.2f}%。WO_CACHE 忙时直接拒收文件，全样本受限平均送达时间将这些未送达字节计到统一的观察终点，避免把拒收造成的短成功样本时间误读为更快送达。",
      '', f"WO_PROTOCOL 已确认丢失 {summaries[1]['loss_pct']:.2f}%，WO_COMPRESSION 为 {summaries[2]['loss_pct']:.2f}%。WO_PROTOCOL 比较的是本轮经本地可靠性扩展的 QUIC BBR 与 TCP CUBIC，不能将差额全部归因于 XGBoost 在线自适应。WO_COMPRESSION 同时改变字节量、编解码时间与模型输入后的协议选择，是系统模块消融。",
      '', (f"FULL 的 {protocol_counts['FULL'].get('QUIC_BBR',0)} 次实际协议选择全部为 QUIC BBR，本轮没有发生在线协议切换。FULL 与 WO_PROTOCOL 的差额反映本轮 QUIC BBR 实现和静态 TCP CUBIC 在这些状态下的组合表现；不能声称已证明动态切换收益。" if len(protocol_counts['FULL'])==1 and 'QUIC_BBR' in protocol_counts['FULL'] else 'FULL 使用的协议次数见后文协议选择表。'),
      '', '## 加法消融：从基线逐项加入单个模块', '',
      '| 新组 | 唯一加入的模块 | 协议选择方式 | 压缩 | 等待队列 |',
      '|---|---|---|---|---|',
      '| ADD_PROTOCOL | 自适应协议选择 | XGBoost，未压缩特征 | 关闭 | 关闭 |',
      '| ADD_COMPRESSION | 实际压缩 | 静态 TCP CUBIC | 开启 | 关闭 |',
      '| ADD_CACHE | Priority-MaxF 缓存 | 静态 TCP CUBIC | 关闭 | 开启 |',
      '', '| 单模块组 | 成功送达率 | 相对 BASELINE 变化 | 确认丢失率 | 受限平均端到端时间(s) |',
      '|---|---:|---:|---:|---:|']
    base_success=next(r['success_delivery_pct'] for r in summaries if r['variant']=='BASELINE')
    for name in ('ADD_PROTOCOL','ADD_COMPRESSION','ADD_CACHE'):
        r=next(r for r in summaries if r['variant']==name)
        lines.append(f"| {name} | {r['success_delivery_pct']:.2f}% | {r['success_delivery_pct']-base_success:+.2f} 个百分点 | {r['loss_pct']:.2f}% | {fmt(r['restricted_mean_delivery_time_s'])} |")
    cache_row=next(r for r in summaries if r['variant']=='ADD_CACHE')
    cache_stream_success=[next(r for r in by_stream if r['variant']=='ADD_CACHE' and r['stream']==s)['success_delivery_pct'] for s in STREAMS]
    cache_file_count=len(read(output/'ADD_CACHE.csv'))
    lines += [
      '', f"本轮 ADD_PROTOCOL 实际协议选择次数：QUIC BBR {protocol_counts['ADD_PROTOCOL'].get('QUIC_BBR',0)}、TCP BBR {protocol_counts['ADD_PROTOCOL'].get('TCP_BBR',0)}、TCP CUBIC {protocol_counts['ADD_PROTOCOL'].get('TCP_CUBIC',0)}。其提升主要对应当前输入下的协议选择结果，不能据此单独证明在线切换本身普遍有益。QUIC 使用本实验的非标准可靠性扩展。",
      '', f"ADD_CACHE 已送达文件 {cache_row['delivered_files']}/{cache_file_count}，字节加权送达率为 {cache_row['success_delivery_pct']:.2f}%。D1–D4 文本流的字节送达率依次为 {cache_stream_success[0]:.2f}%、{cache_stream_success[1]:.2f}%、{cache_stream_success[2]:.2f}%、{cache_stream_success[3]:.2f}%，视频和图片分别为 {cache_stream_success[4]:.2f}% 和 {cache_stream_success[5]:.2f}%；文件数与字节数的统计口径应分别解读。",
      '', '以上是同一种子与链路轨迹下的观测差，不是多随机种子的显著性结论。ADD_COMPRESSION 的对照包含真实编码大小及实测编码/解码时间；ADD_CACHE 的对照启用完整文件等待队列与 Priority-MaxF 淘汰。'
    ]
    lines += [
      '', '本轮完成生成的 D1/D3 小批次编码体积分别为原始的 '+f"{codec_totals[0]['encoded_over_raw']:.2f}、{codec_totals[2]['encoded_over_raw']:.2f} 倍，说明它们在此批次粒度压缩无收益。图片和视频的实际编码体积显著较小，主导了总体传输负载变化。",
      '', f"完整生成文件的编码总量折合 3600 s 平均 {8*sum(c['encoded_bytes'] for c in codec_totals)/cfg['duration_s']/1e6:.3f} Mbps，低于 2 Mbps 链路容量；这只是事后源负载统计，并未替代逐状态网络输入。WO_CACHE 仍会丢失，因为前一个完整文件在服务时，新到的文件没有等待位置。",
    ]
    lines += ['', '**丢失与未交付分开统计。** 本轮已确认永久丢失指 N1 无等待队列而拒收，或有限缓存淘汰；若以后出现已确认的传输终止失败，也应计入永久丢失。物理包丢失可能经重传恢复，不能直接相加为文件丢失。已生成但仍在组装、编码、等待、传输或解码的数据列为待完成，不能并入已确认永久丢失率。',
      '', '原始等价值使用对应源文件/批次的原始字节数，不使用全局平均压缩比。三个比例按原始字节加权：成功送达率 + 已确认永久丢失率 + 待完成率 = 100%。',
      '', '## 各类数据已确认丢失率', '', '| 组别 | D1 | D2 | D3 | D4 | V1 | I1 |','|---|---:|---:|---:|---:|---:|---:|']
    for v in VARIANTS:lines.append('| '+v+' | '+' | '.join(f"{next(r for r in by_stream if r['variant']==v and r['stream']==s)['loss_pct']:.2f}%" for s in STREAMS)+' |')
    lines += ['', '## 各类数据成功送达率', '', '| 组别 | D1 | D2 | D3 | D4 | V1 | I1 |','|---|---:|---:|---:|---:|---:|---:|']
    for v in VARIANTS:lines.append('| '+v+' | '+' | '.join(f"{next(r for r in by_stream if r['variant']==v and r['stream']==s)['success_delivery_pct']:.2f}%" for s in STREAMS)+' |')
    lines += ['', '## 观察终点时的文件状态与传输停滞审计', '',
      '| 组别 | 已送达 | 缓存淘汰 | 忙时拒收 | 排队中 | 编码/解码/组装中 | 传输中 | 最老传输中对象停留(s) |',
      '|---|---:|---:|---:|---:|---:|---:|---:|']
    stall_summaries=[]
    for v in VARIANTS:
        state_rows=read(output/(v+'.csv')); counts=Counter(r['status'] for r in state_rows)
        ages=[horizon-float(r['tx_start_s']) for r in state_rows if r['status'] in ('in_service','in_transport') and float(r['tx_start_s'])>=0]
        if any(age>=600 for age in ages):
            stall_summaries.append(f'{v} 有 {sum(age>=600 for age in ages)} 个对象传输停留超过 600 s，最长 {max(ages):.1f} s')
        lines.append(f"| {v} | {counts.get('delivered',0)} | {counts.get('cache_evicted',0)} | {counts.get('source_dropped',0)} | {counts.get('queued',0)} | {sum(counts.get(k,0) for k in ('assembling','encoding','decoding'))} | {counts.get('in_service',0)+counts.get('in_transport',0)} | {fmt(max(ages) if ages else '')} |")
    lines += ['', ('；'.join(stall_summaries)+'。这些组的送达率包含当前传输停滞的影响，不能直接解释为模型或缓存策略的因果效果。' if stall_summaries else '八组均未发现超过 600 s 的传输停滞。')+'N3 对每个完整收到的编码载荷逐字节校验；`audit_results.py` 核查字节记账、文件时间顺序和模型预测。未送达但未明确拒收/淘汰的字节继续列为待完成。',
      '', '各流的待完成率、字节数和文件数详见 `by-stream.csv`。', '', '## 实际采用的配置', '',
      '- 模型：使用 `04_ablation_experiments/xgboost_features/model/` 中的 `xgboost.json` 与 `preprocessor.joblib`。',
      '- 三种真实协议：ns-3.42 TCP CUBIC、TCP BBR，以及 SIGNET 的 QUIC BBR 模块。不会把某协议预测替换成另一协议或吞吐系数。各协议模块版本与补丁见实验目录。QUIC 接收端会经同一链路显式请求缺失的流字节，发送端把历史载荷放入调度器的重传优先队列，仍受 QUIC 拥塞窗口和实际瓶颈链路约束；这是非标准 QUIC 可靠性扩展。BBR 算法未改，但本轮不能直接视为第一阶段或标准 QUIC 的传输性能。',
      '- 拓扑 N0—N1—N2—N3：N0→N1 为固定 TCP CUBIC 的 100 Mbps 接入；N1 为应用网关，收齐原始文件并校验后开始编码；N1→N2 为 2 Mbps 瓶颈；N2→N3 为 100 Mbps。接入/出口传播延迟 0 ms，瓶颈传播延迟为时序 RTT/2，双向独立按每个当前状态的概率丢包。',
      f'- 链路采用第一阶段 seed=31、0.5 min 间隔的 121 个原始状态，逐状态更新，无均值替代。源数据生成于前 {horizon:g} s；本报告只计入该截止时刻的结果。',
      '- 组装：D1/D2/D3/D4 最长等待为 120/300/1/1800 s，原文件大小为大小上限。文本保留本地真实行内容与行长，按每流目标 Mbps 对累计原始字节节奏调度，源文件耗尽后循环回放；表头按批次携带。5 个文本传感器按给定的 Mbps 合并为每类 1 路总源流，没有单独建立每台传感器的连接或队列。',
      '- 图片：九图原始大小中位数对应的真实 PNG（258715 B），每 5 s 一张；JPEG-Q75-optimize 是本轮候选配置，没有声称最优。视频：九个实际文件顺序循环，按 1.667848 Mbps（208481 B/s）送入 N1，收齐一个完整源片段后编码；本轮沿用既有 2 Mbps 配置的 S1/S2 文件选择。',
      '- ' + SOURCE_NOTE,
      '- 本组使用 `prepared/codec-measurements.json` 记录的实测载荷大小及处理时间。',
      '- 系统实验的文本编码采用 D1/D3 Parquet+ZSTD level 6，D2 gzip level 6，D4 Chimp 语义 ADCP、1024 行分段的 Python 实现。耗时随准备输入的机器和编码器版本变化。',
      '- 编解码对每份不同原始内容实际执行、写出产物并验证。相同内容重复出现时复用其实际编码字节及该内容的实测耗时；没有使用旧报告比率或平均比率。ns-3 按 N1 收齐时刻触发对应编码时延，传输真实产物，并在 N3 校验完整字节。',
      '- 缓存粒度为完整待发文件，50,000,000 B，按 MaxF 分数 w/(1+rho) 选择/淘汰（w∝流编号^-1.5，rho 为该流实际字节产生率×当前文件实际压缩比/当前带宽）。文件所有字节交给有限的协议发送缓冲后释放当前服务项；协议继续真实确认和重传。每种协议连接可复用，第一次握手通过真实链路。',
      '- TCP 发送/接收缓冲为 131072 B；QUIC stream 初始接收额度匹配 131072 B，随接收和 ACK 更新。N1 编码任务与 N3 解码任务使用独立计时事件，不限制并行度，未模拟 CPU 竞争。',
      '- No-Cache 只有一个正在服务的文件；忙时新到文件丢弃，无应用等待队列。所有组保留相同的组装区、一个在服务文件和协议自身缓冲；50 MB 不是节点全部 RAM 上限。等待队列峰值来自原始轨迹；其峰值出现于 3600 s 前。',
      '- 每个待服务文件在发送开始时按该时刻状态选择协议，并在文件传输期间保持协议。为避免跨语言调用延迟，先对每个文件、每个可能链路状态用完整模型推理，仿真时读取当前状态的精确预测；这不是锚点吞吐查表。链路物理状态会在传输期间持续更新。',
      '- 模型业务特征采用文件实际字节数、1448 B 分片分布和该流实际生成率推导的名义间隔；不是瞬时 TCP 拥塞窗口的测量值。`model-inputs.json` 保存可重建的特征及逐状态预测。',
      '', '## 各类数据的生成速率', '',
      '参数表的 Mbps 列是本轮采用的总源速率目标；文本按真实输入记录的累计字节节奏控制到达时刻，图像与视频按表列频率/目标速率生成。实测平均值按 3600 s 内生成的原始字节统计，文本值包含批次表头，首末记录会带来轻微偏差。文本批次在达到最大等待时间或原始样本文件大小上限时组装，先到者触发。',
      '', '| 流/类型 | 本轮到达节奏 | 表列大小；本地样本大小 | 目标速率 | 实测平均原始速率 | 表列采样频率/设备数 | 组装设置 |','|---|---|---|---:|---:|---|---|']
    table=cfg['user_rate_table']
    cadences=[
      '真实行长按 Mbps 目标 pacing','真实行长按 Mbps 目标 pacing',
      '真实行长按 Mbps 目标 pacing','真实行长按 Mbps 目标 pacing',
      f"按 {cfg['video_bytes_per_second']:,} B/s 字节 pacing",f"1 张/{cfg['image_period_s']:g} s",
    ]
    for i,(s,r,cadence) in enumerate(zip(STREAMS,cfg['raw_rates_mbps'],cadences)):
        bps=r*1e6/8
        assembly=(f"最长等待 {cfg['text_max_wait_s'][i]:g} s；先到最大等待或原始样本文件大小" if i<4 else
                  '收齐一个视频片段后在 N1 编码' if i==4 else '单张图片到达后在 N1 编码')
        lines.append(f'| {s} | {cadence} | {record_size_display[i]} | {table[i]["target_mbps"]:.9f} Mbps | {bps:,.3f} B/s（{r:.9f} Mbps） | {table[i]["record_period_s"]:g} s/次 × {table[i]["sensors"]} | {assembly} |')
    lines += ['', '设备数按参数表计入源速率，但仿真将每类聚合为一路，不为每台设备建立独立连接或队列。实际来源文件缺少足够的设备 ID，不能据此恢复每台传感器各自的内容序列。',
      '', '表内两处参数与 Mbps 列不能同时成立：D2 的 43 B×5 台÷12 s 推算为 0.000143333 Mbps，与给定 0.000028665 Mbps 相差约 5 倍；视频 4,354,778 B 每秒对应 34.838224 Mbps，与给定 1.667848 Mbps 不一致。本轮按明示 Mbps 列控制总源速率；视频按 208,481 B/s 到达，因此约每 20.9 s 收齐一段 4.35 MB 视频后交 N1 编码。',
      '', 'D4 原始日志中每个采集时刻通常有一条 adcp_raw_data 和一条 adcp_preprocessing_data 日志行；本轮按真实日志行内容生成，但通过目标 Mbps 调整到达时刻。每批记录数由组装等待和原文件大小上限决定，不等同于表中的物理观测频率。',
      '', '## 完整对象的原始记录数与源端分片数', '',
      f"下表只统计源端在 {cfg['duration_s']:g} s 内完整生成的对象。一个对象对应一批文本、一段视频或一张图片。区间给出同一数据流中各完整对象的最小值和最大值。未完成对象的已生成字节仍计入送达率的分母。", '',
      '| 流 | 完整对象数 | 每个对象的原始记录数 | 原始记录总数 | 每个对象的源端分片数 | 源端分片总数 |',
      '|---|---:|---:|---:|---:|---:|', *count_rows,
      '', f'D1–D4 的完整文本批次共含 **{text_records:,} 条原始记录**，对应 **{text_chunks:,} 个源端分片**。批次表头计入分片数，不计入原始记录数。D3 循环读取时，末尾无换行符的截断行单独计为一条输入记录。D4 按日志行计数，同一时刻的原始日志和预处理日志各计一行。',
      '', '源节点 N0 按表列 UDP 载荷上限分别切分批次表头、每条记录和每个媒体文件。每个源端分片对应 `events.tsv` 中的一次生成事件。此处的分片数不含编码后的传输分片或 TCP/QUIC 重传。',
      '', '组装与压缩发生在 N1，即本轮拓扑中的首个路由/缓存节点（可作为基站或观测网关建模）。N1 按文件 ID 和偏移重组，收齐压缩对象后才开始编码并向 N2 发送。准备阶段预先生成原始/编码产物用于仿真回放，不表示传感器在仿真中先把多条记录压缩成文件。',
    ]
    if any('chunk_count' not in item for item in definitions):
        lines += ['', '归档版 `files.json` 的 `record_count` 保存了每个对象的计划分片数。本表按源文件的记录顺序还原文本记录数，逐批核对文本内容的 SHA-256，并按 `events.tsv` 统计实际生成的分片数。']
    lines += ['', '## 本轮组装文件的实际编码体积', '', '| 类别 | 完整生成的文件数 | 原始总量(MB) | 编码总量(MB) | 编码/原始 |','|---|---:|---:|---:|---:|']
    for c in codec_totals:lines.append(f"| {c['stream']} | {c['complete_files']} | {c['raw_bytes']/1e6:.3f} | {c['encoded_bytes']/1e6:.3f} | {c['encoded_over_raw']:.3f} |")
    lines += ['', '仅统计源端在 3600 s 内完整生成的文件；视频末尾不足一段的部分不计入。这里每个组装文件都使用实际编码产物计算，没有借用整个原文件的压缩比。比值大于 1 表示本轮小批次编码反而增大了传输字节量。',
      '', '## 各类数据的全样本受限平均送达时间', '', '| 组别 | D1(s) | D2(s) | D3(s) | D4(s) | V1(s) | I1(s) |','|---|---:|---:|---:|---:|---:|---:|']
    for v in VARIANTS:
        values=[]
        for st in STREAMS:
            row=next(r for r in by_stream if r['variant']==v and r['stream']==st)
            values.append(fmt(row['restricted_mean_delivery_time_s']))
        lines.append('| '+v+' | '+' | '.join(values)+' |')
    lines += ['', f'按每类实际生成的原始字节加权；未送达字节按统一观察终点 {horizon:g} s 赋予惩罚值。条件于成功文件的耗时只作为诊断数据保留在 `summary.csv` 和 `by-stream.csv` 的 `success_only_*` 列，不用于组间主比较。', '']
    lines += ['', '## 已进入传输文件的协议选择次数', '', '| 组别 | TCP CUBIC | TCP BBR | QUIC BBR |','|---|---:|---:|---:|']
    for v,c in protocol_counts.items():lines.append(f"| {v} | {c.get('TCP_CUBIC',0)} | {c.get('TCP_BBR',0)} | {c.get('QUIC_BBR',0)} |")
    lines += ['', '计数只包含已开始协议传输的文件。等待期间被缓存淘汰，或无等待队列而在忙时拒收的文件，在协议选择前就被丢弃，协议字段为 -1，因此不计入上表。WO_PROTOCOL 和 BASELINE 中实际进入传输的文件都使用 TCP CUBIC。', '']
    lines += ['', '## 结论适用范围', '',
      '本轮系统缓存项是文件，第三阶段原实验缓存项是 packet/chunk；文件在服务时不可抢占会造成大视频阻塞后续小文件。这是本轮明确记录的集成参数，不应把差异全部归因于 MaxF。',
      '', 'D1/D3 的 Parquet 是规范化字段表，D4 的 Chimp 只保留 ADCP 数值观测，不保留日志中的全部字面文本；沿用第二阶段语义口径。编码文件完整交付不等于原始 TXT/LOG 文件字节级恢复。压缩模块消融同时包含该预处理效果，不能声称严格分离了“纯编码算法”贡献。图片/视频为有损编码，此轮未评估画质；各类型压缩的数据保真范围不同。',
      '', '若 FULL 的预测在所有实际状态都相同，应解释为本次负载上模型选择该静态协议，不能证明在线切换机制有收益。截止时待完成的数据保持独立统计，不计入确认丢失。',
      '', '## 可核查产物', '',
      '- `summary.csv`、`by-stream.csv`、`actual-codec-totals.csv`：总体、各类数据和本轮真实编码体积统计。',
      '- 每组 CSV：每个文件在 3600 s 的状态及截至此时的组装、就绪、发送、接收、解码完成时刻。',
      '- 每组 `.decisions.csv`：发送时的协议、原始链路状态。',
      f'- 输入目录 `{args.prepared}` 中的 `codec-measurements.json` 和 `assets/` 保存实际测量记录和载荷。',
      '- 输入目录下的 `events.tsv`、`files.json`、`link.csv`：共用来源事件、文件定义与原始状态时序。',
      '']
    (output/'report.md').write_text('\n'.join(lines),encoding='utf-8')
    print(json.dumps(summaries,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prepared',type=Path,default=HERE/'prepared');p.add_argument('--output',type=Path);p.add_argument('--binary',type=Path,default=BINARY);p.add_argument('--quic-lib-dir',type=Path,default=QUIC_LIB_DIR);p.add_argument('--summarize-only',action='store_true');p.add_argument('--skip-summary',action='store_true');p.add_argument('--seed',type=int,default=31);p.add_argument('--workers',type=int,default=2);p.add_argument('--variants',nargs='+',choices=VARIANTS,default=VARIANTS);args=p.parse_args()
    args.prepared=args.prepared.resolve()
    args.output=(args.output or OCEAN_ROOT/'runs/system_ablation'/f'seed-{args.seed}').resolve()
    args.output.mkdir(parents=True,exist_ok=True)
    config=json.loads((args.prepared/'run-config.json').read_text())
    if not args.summarize_only:
        binary=args.binary.expanduser().resolve()
        if not binary.is_file():p.error(f'Simulator binary not found: {binary}')
        with (args.prepared/'files.tsv').open(newline='') as handle:
            paths = {row[key] for row in csv.DictReader(handle, delimiter='\t') for key in ('raw_path', 'encoded_path')}
        missing = [name for name in paths if not (args.prepared / name).is_file()]
        if missing:
            p.error(f'Missing {len(missing)} prepared files (e.g. {min(missing)}). Check the inputs and run restore_media.py for archived media.')
        env=os.environ.copy()
        library_dirs=[str(args.quic_lib_dir.expanduser().resolve()),str(NS3/'build/lib')]
        # Prefer the selected QUIC module over the system ns-3 build.
        var = 'DYLD_LIBRARY_PATH' if sys.platform == 'darwin' else 'LD_LIBRARY_PATH'
        env[var] = os.pathsep.join(library_dirs + ([env[var]] if env.get(var) else []))
        def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
        library=args.quic_lib_dir.expanduser().resolve()/('libns3.42-quic-optimized.dylib' if sys.platform == 'darwin' else 'libns3.42-quic-optimized.so')
        (args.output/'execution.json').write_text(json.dumps(dict(seed=args.seed,binary=str(binary),binary_sha256=sha(binary),quic_library=str(library),quic_library_sha256=sha(library) if library.is_file() else None,prepared=str(args.prepared),working_directory=str(args.prepared),config=config),ensure_ascii=False,indent=2)+'\n')
        def run(v):
            command=[str(binary),f'--input={args.prepared}',f'--output={(args.output/(v+".csv")).resolve()}',f'--variant={v}',f'--duration={config["duration_s"]}',f'--drain={config["drain_s"]}',f'--cacheBytes={config["cache_bytes"]}',f'--seed={args.seed}']
            print('RUN',v,flush=True);start=time.perf_counter()
            with (args.output/(v+'.log')).open('w') as log:subprocess.run(command,check=True,stdout=log,stderr=subprocess.STDOUT,cwd=args.prepared,env=env)
            if 'QUIC_ABORT' in (args.output/(v+'.log')).read_text():raise RuntimeError(v+' encountered a QUIC connection abort; do not summarize as a valid ablation')
            print('DONE',v,round(time.perf_counter()-start,1),'wall seconds',flush=True)
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(run,args.variants))
    if not args.skip_summary:summarize(args.output)
