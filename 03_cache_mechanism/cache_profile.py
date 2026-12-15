"""Table 5-1 sources for the two packet-level cache experiments, in D1..D4,V1,I1 order."""

RECORD_SIZES = (76, 43, 128, 1041, 208_481, 258_715)
PACKET_SIZES = (76, 43, 128, 1041, 1_472, 1_472)
PERIOD_SECONDS = (12, 12, 0.02, 120, 1, 5)
# Table 5-1 displays rounded rates. Derive the scheduler inputs from the periods.
RATES_MBPS = tuple(size * 8 / (period * 1_000_000)
                   for size, period in zip(RECORD_SIZES, PERIOD_SECONDS))

# Exact inputs used for the delivered PDF's Figure 5, Table 5-3 and Appendix 4.
ARCHIVE_RECORD_SIZES = (*RECORD_SIZES[:4], 4_354_778, RECORD_SIZES[5])
ARCHIVE_RATES_MBPS = (0.000050665, 0.000028665, *RATES_MBPS[2:])
