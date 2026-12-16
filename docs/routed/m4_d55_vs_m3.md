## Provenance

| | Reference | New |
|---|---|---|
| LibreLane (resolved.json) | 3.1.0rc1 | 3.1.0rc1 |
| DESIGN_NAME | tt_um_hashinisraq_protoemu | tt_um_hashinisraq_protoemu |
| PDK | ihp-sg13cmos5l | ihp-sg13cmos5l |
| STD_CELL_LIBRARY | sg13cmos5l_stdcell | sg13cmos5l_stdcell |
| CLOCK_PERIOD | 33.333 | 33.333 |
| PL_TARGET_DENSITY_PCT | 60 | 55 |
| Flip-flops (netlist) | 3238 | 3270 |
| Flip-flops only in this run | - | u_core.g_eng[0].u_eng.ts[0], u_core.g_eng[0].u_eng.ts[10], u_core.g_eng[0].u_eng.ts[11], u_core.g_eng[0].u_eng.ts[12], u_core.g_eng[0].u_eng.ts[13], u_core.g_eng[0].u_eng.ts[14], u_core.g_eng[0].u_eng.ts[15], u_core.g_eng[0].u_eng.ts[1], u_core.g_eng[0].u_eng.ts[2], u_core.g_eng[0].u_eng.ts[3], u_core.g_eng[0].u_eng.ts[4], u_core.g_eng[0].u_eng.ts[5], u_core.g_eng[0].u_eng.ts[6], u_core.g_eng[0].u_eng.ts[7], u_core.g_eng[0].u_eng.ts[8], u_core.g_eng[0].u_eng.ts[9], u_core.presc_q[0], u_core.presc_q[1], u_core.presc_q[2], u_core.presc_q[3], u_core.presc_q[4], u_core.presc_q[5], u_core.presc_q[6], u_core.presc_q[7], u_core.ts_div_q[0], u_core.ts_div_q[1], u_core.ts_div_q[2], u_core.ts_div_q[3], u_core.ts_div_q[4], u_core.ts_div_q[5], u_core.ts_div_q[6], u_core.ts_div_q[7] |

## Area

| Metric | Reference | New | Delta |
|---|---|---|---|
| `design__instance__count__stdcell` | 43227 | 43594 | +367 |
| `design__instance__area__stdcell` | 592775 | 598803 | +6028 |
| `design__instance__utilization` | 0.490638 | 0.495627 | +0.004989 |
| `design__instance__count__class:sequential_cell` | 3238 | 3270 | +32 |
| `route__wirelength` | 2524834 | 3171498 | +6.467e+05 |
| `antenna_diodes_count` | 118 | 64 | -54 |
| `route__drc_errors` | 0 | 0 | +0 |
| `route__antenna_violation__count` | 0 | 0 | +0 |
| `magic__drc_error__count` | 0 | 0 | +0 |
| `design__lvs_error__count` | 0 | 0 | +0 |

## Timing (post-route STA)

| Corner | Setup WS | Setup TNS | Setup vios | Hold WS | Hold TNS | Hold vios |
|---|---|---|---|---|---|---|
| nom_fast_1p32V_m40C | +21.0219 -> +21.0333 | +0.0000 -> +0.0000 | 0 -> 0 | +0.0334 -> +0.0010 | +0.0000 -> +0.0000 | 0 -> 0 |
| nom_slow_1p08V_125C | +12.9335 -> +6.7386 | +0.0000 -> +0.0000 | 0 -> 0 | +0.5366 -> +0.5395 | +0.0000 -> +0.0000 | 0 -> 0 |
| nom_typ_1p20V_25C | +18.0227 -> +16.5266 | +0.0000 -> +0.0000 | 0 -> 0 | +0.2128 -> +0.2002 | +0.0000 -> +0.0000 | 0 -> 0 |

Worst path per corner (start -> end by RTL register / port name):

| Check | Corner | Run | Slack | Arrival | Required | Cells | Start -> end |
|---|---|---|---|---|---|---|---|
| setup | nom_fast_1p32V_m40C | ref | +21.0219 | 12.485 | 33.507 | 68 | `rst_n` -> `u_core.g_eng[1].u_eng.rx_mem[3][15]` |
| setup | nom_fast_1p32V_m40C | new | +21.0333 | 12.847 | 33.880 | 64 | `rst_n` -> `u_core.g_eng[0].u_eng.rx_mem[3][5]` |
| setup | nom_slow_1p08V_125C | ref | +12.9335 | 21.017 | 33.950 | 68 | `rst_n` -> `u_core.g_eng[1].u_eng.rx_mem[3][15]` |
| setup | nom_slow_1p08V_125C | new | +6.7386 | 27.766 | 34.505 | 104 | `_00002_` -> `u_core.g_eng[0].u_eng.rx_mem[3][5]` |
| setup | nom_typ_1p20V_25C | ref | +18.0227 | 15.655 | 33.678 | 68 | `rst_n` -> `u_core.g_eng[1].u_eng.rx_mem[3][15]` |
| setup | nom_typ_1p20V_25C | new | +16.5266 | 17.618 | 34.144 | 104 | `_00002_` -> `u_core.g_eng[0].u_eng.rx_mem[3][5]` |
| hold | nom_fast_1p32V_m40C | ref | +0.0334 | 0.930 | 0.896 | 28 | `u_core.sync1[9]` -> `u_core.g_eng[0].u_eng.pins_in[9]` |
| hold | nom_fast_1p32V_m40C | new | +0.0010 | 1.271 | 1.270 | 30 | `u_core.g_eng[2].u_eng.rx_rd[0]` -> `_00023_` |
| hold | nom_slow_1p08V_125C | ref | +0.5366 | 2.046 | 1.510 | 28 | `u_core.sync1[7]` -> `u_core.g_eng[0].u_eng.pins_in[7]` |
| hold | nom_slow_1p08V_125C | new | +0.5395 | 2.583 | 2.043 | 36 | `eng0.x[1]` -> `eng0.x[2]` |
| hold | nom_typ_1p20V_25C | ref | +0.2128 | 1.335 | 1.123 | 28 | `u_core.sync1[7]` -> `u_core.g_eng[0].u_eng.pins_in[7]` |
| hold | nom_typ_1p20V_25C | new | +0.2002 | 1.785 | 1.585 | 36 | `eng0.x[1]` -> `eng0.x[2]` |

## Design-rule violations (max slew / cap / fanout)

| Corner | Check | Pins ref -> new | Logical nets ref -> new | Unchanged | New | Fixed | New touching new-only flops |
|---|---|---|---|---|---|---|---|
| nom_fast_1p32V_m40C | cap | 80 -> 262 | 38 -> 144 | 17 | 127 | 21 | 28 |
| nom_fast_1p32V_m40C | slew | 0 -> 15 | 0 -> 8 | 0 | 8 | 0 | 2 |
| nom_fast_1p32V_m40C | fanout | 60 -> 42 | 31 -> 30 | 15 | 15 | 16 | 0 |
| nom_slow_1p08V_125C | cap | 78 -> 259 | 38 -> 143 | 17 | 126 | 21 | 28 |
| nom_slow_1p08V_125C | slew | 219 -> 717 | 42 -> 119 | 10 | 109 | 32 | 30 |
| nom_slow_1p08V_125C | fanout | 60 -> 42 | 31 -> 30 | 15 | 15 | 16 | 0 |
| nom_typ_1p20V_25C | cap | 78 -> 259 | 38 -> 143 | 17 | 126 | 21 | 28 |
| nom_typ_1p20V_25C | slew | 24 -> 126 | 8 -> 38 | 0 | 38 | 8 | 9 |
| nom_typ_1p20V_25C | fanout | 60 -> 42 | 31 -> 30 | 15 | 15 | 16 | 0 |

### nom_fast_1p32V_m40C

**max cap**

- unchanged (17):
  - `rst_n` (25 pins)
  - `h_data[3]` (11 pins)
  - `h_data[2]` (8 pins)
  - `h_data[4]` (7 pins)
  - `h_data[7]` (7 pins)
  - `h_data[0]` (7 pins)
  - `h_data[5]` (6 pins)
  - `h_data[1]` (6 pins)
  - `h_data[14]` (5 pins)
  - `h_data[6]` (4 pins)
  - `h_data[12]` (4 pins)
  - `h_data[15]` (4 pins)
  - `h_data[8]` (4 pins)
  - `h_data[11]` (3 pins)
  - `h_data[10]` (3 pins)
  - `h_data[9]` (3 pins)
  - `h_data[13]` (2 pins)
- new (127):
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[0][0], u_core.g_eng[0].u_eng.cfg[0][10], u_core.g_eng[0].u_eng.cfg[0][11] +98] (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (5 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[23][0], u_core.g_eng[0].u_eng.imem[23][10], u_core.g_eng[0].u_eng.imem[23][11] +58] (4 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[1].u_eng.autopull, u_core.g_eng[1].u_eng.autopush, u_core.g_eng[1].u_eng.cfg[0][0] +128] (4 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[58], u_core.dbg_flat[59], u_core.dbg_flat[60] +83] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (2 pins)
  - `h_addr[3]` (2 pins)
  - `h_eng[0]` (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[21][0], u_core.g_eng[0].u_eng.imem[21][10], u_core.g_eng[0].u_eng.imem[21][11] +61] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +107] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.err[0], u_core.err[10], u_core.err[12] +100] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1], u_core.g_eng[0].u_eng.cfg[9][2] +63] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +112] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[24][0], u_core.g_eng[0].u_eng.imem[24][10], u_core.g_eng[0].u_eng.imem[24][11] +53] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +109] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +549] -> [u_core.dbg_flat[53], u_core.g_eng[0].u_eng.rx_mem[0][0], u_core.g_eng[0].u_eng.rx_mem[1][0] +2] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +581] -> [u_core.dbg_flat[57], u_core.g_eng[0].u_eng.rx_mem[0][4], u_core.g_eng[0].u_eng.rx_mem[1][4] +2] (1 pins) **touches new-only flops**
  - logic [-] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - logic [u_core.dbg_flat[348], u_core.dbg_flat[349], u_core.dbg_flat[350] +10] -> [u_core.dbg_flat[268], u_core.dbg_flat[269], u_core.dbg_flat[284] +124] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +112] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.pins_in[2]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +620] -> [u_core.g_eng[2].u_eng.rx_mem[0][3], u_core.g_eng[2].u_eng.rx_mem[1][3], u_core.g_eng[2].u_eng.rx_mem[2][3] +1] (1 pins) **touches new-only flops**
  - `u_core.e_out_val[53]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +641] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][15], u_core.g_eng[0].u_eng.tx_mem[1][15], u_core.g_eng[0].u_eng.tx_mem[2][15] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +98] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +61] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +295] (1 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +221] (1 pins)
  - `u_core.e_oe_val[59]` (1 pins)
  - logic [h_eng[0], h_eng[1], h_eng[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +326] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +585] -> [u_core.dbg_flat[58], u_core.dbg_flat[89], u_core.e_out_own[5] +5] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[5]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +638] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (1 pins) **touches new-only flops**
  - logic [u_core.dbg_flat[357], u_core.dbg_flat[358], u_core.dbg_flat[359]] -> [u_core.dbg_flat[357], u_core.err[2], u_core.g_eng[2].u_eng.tx_mem[0][0] +65] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +595] -> [u_core.dbg_flat[61], u_core.dbg_flat[92], u_core.e_oe_own[16] +10] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[15]` (1 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[6][0], u_core.g_eng[0].u_eng.cfg[6][1], u_core.g_eng[0].u_eng.cfg[6][2] +78] (1 pins)
  - `u_core.allow_eff[40]` (1 pins)
  - `u_core.allow_eff[42]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[1]` (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][4], u_core.g_eng[0].u_eng.tx_mem[1][4], u_core.g_eng[0].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +65] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +589] -> [u_core.e_oe_own[17], u_core.e_oe_val[17], u_core.e_out_own[17] +2] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[12]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +462] -> [u_core.err[14]] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +613] -> [u_core.dbg_flat[188], u_core.dbg_flat[219], u_core.g_eng[1].u_eng.rx_mem[0][7] +3] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +413] -> [u_core.dbg_flat[104], u_core.dbg_flat[105], u_core.dbg_flat[106] +64] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][2], u_core.g_eng[2].u_eng.rx_mem[1][2], u_core.g_eng[2].u_eng.rx_mem[2][2] +1] (1 pins) **touches new-only flops**
  - `u_core.dbg_flat[278]` (1 pins)
  - `u_core.e_out_val[57]` (1 pins)
  - `u_core.e_oe_own[58]` (1 pins)
  - `u_core.e_out_val[48]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[53], u_core.dbg_flat[54], u_core.dbg_flat[55] +53] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][13], u_core.g_eng[0].u_eng.tx_mem[1][13], u_core.g_eng[0].u_eng.tx_mem[2][13] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +92] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][12], u_core.g_eng[0].u_eng.tx_mem[1][12], u_core.g_eng[0].u_eng.tx_mem[2][12] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +89] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][14], u_core.g_eng[0].u_eng.tx_mem[1][14], u_core.g_eng[0].u_eng.tx_mem[2][14] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +95] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[13]` (1 pins)
  - `u_core.e_out_val[45]` (1 pins)
  - `u_core.e_out_val[51]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +61] (1 pins)
  - `u_core.g_eng[2].u_eng.rx_rd[1]` (1 pins)
  - `u_core.g_eng[1].u_eng.en` (1 pins)
  - `u_core.g_eng[2].u_eng.irq` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][6], u_core.g_eng[0].u_eng.tx_mem[1][6], u_core.g_eng[0].u_eng.tx_mem[2][6] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +71] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[6]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[2].u_eng.imem[13][0], u_core.g_eng[2].u_eng.imem[13][10], u_core.g_eng[2].u_eng.imem[13][11] +13] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +6] -> [u_core.g_eng[0].u_eng.autopull, u_core.g_eng[0].u_eng.autopush, u_core.g_eng[0].u_eng.cfg[0][0] +390] (1 pins)
  - `u_core.dbg_flat[53]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +628] -> [-] (1 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[101], u_core.dbg_flat[102] +313] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[19][0], u_core.g_eng[0].u_eng.imem[19][10], u_core.g_eng[0].u_eng.imem[19][11] +61] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +1031] (1 pins)
  - `u_core.e_oe_own[54]` (1 pins)
  - `h_eng[1]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[15]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[0]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +67] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][7], u_core.g_eng[0].u_eng.tx_mem[1][7], u_core.g_eng[0].u_eng.tx_mem[2][7] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +74] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][10], u_core.g_eng[0].u_eng.tx_mem[1][10], u_core.g_eng[0].u_eng.tx_mem[2][10] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +83] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][9], u_core.g_eng[0].u_eng.tx_mem[1][9], u_core.g_eng[0].u_eng.tx_mem[2][9] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +80] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +314] -> [u_core.dbg_flat[60], u_core.dbg_flat[61], u_core.dbg_flat[62] +95] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][0], u_core.g_eng[0].u_eng.tx_mem[1][0], u_core.g_eng[0].u_eng.tx_mem[2][0] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[21], u_core.dbg_flat[37] +49] (1 pins)
  - `u_core.e_oe_own[56]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +1] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +201] (1 pins)
  - `u_core.allow_eff[41]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[11]` (1 pins) **touches new-only flops**
  - logic [h_eng[0], h_eng[1], h_eng[2] +1] -> [u_spi.rd_latch[12], u_spi.rd_latch[14], u_spi.rd_latch[15] +5] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[7]` (1 pins) **touches new-only flops**
  - `u_core.e_oe_own[52]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[12]` (1 pins)
  - `u_core.dbg_flat[256]` (1 pins)
  - `u_core.allow_eff[37]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[13]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +13] -> [-] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[5]] (1 pins)
  - `u_core.e_oe_val[53]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +622] -> [-] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[3]` (1 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[2].u_eng.imem[20][0], u_core.g_eng[2].u_eng.imem[20][10], u_core.g_eng[2].u_eng.imem[20][11] +13] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[4]` (1 pins) **touches new-only flops**
  - `u_core.dbg_flat[60]` (1 pins)
  - logic [h_addr[3], u_core.dbg_flat[359], u_core.g_eng[0].u_eng.ts[10]] -> [u_spi.rd_latch[10]] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][5], u_core.g_eng[0].u_eng.tx_mem[1][5], u_core.g_eng[0].u_eng.tx_mem[2][5] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[1] +68] (1 pins)
  - logic [u_core.presc_q[0], u_core.presc_q[1], u_core.presc_q[2] +13] -> [u_core.g_eng[0].u_eng.ts[0], u_core.g_eng[0].u_eng.ts[10], u_core.g_eng[0].u_eng.ts[11] +21] (1 pins) **touches new-only flops**
  - `u_core.dbg_flat[263]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][2], u_core.g_eng[0].u_eng.tx_mem[1][2], u_core.g_eng[0].u_eng.tx_mem[2][2] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +57] (1 pins)
  - `u_core.g_eng[0].u_eng.irq` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][1], u_core.g_eng[0].u_eng.tx_mem[1][1], u_core.g_eng[0].u_eng.tx_mem[2][1] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +53] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +10] -> [u_spi.rd_latch[8]] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +18] -> [u_spi.rd_latch[12]] (1 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[212] +62] -> [u_spi.rd_latch[0]] (1 pins)
  - `u_core.flags[3]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][11], u_core.g_eng[0].u_eng.tx_mem[1][11], u_core.g_eng[0].u_eng.tx_mem[2][11] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +86] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +323] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[2]` (1 pins) **touches new-only flops**
  - `u_core.e_out_own[56]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[6]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][8], u_core.g_eng[0].u_eng.tx_mem[1][8], u_core.g_eng[0].u_eng.tx_mem[2][8] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +77] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[16][0], u_core.g_eng[0].u_eng.imem[16][10], u_core.g_eng[0].u_eng.imem[16][11] +53] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[8]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +171] -> [u_core.dbg_flat[138], u_core.dbg_flat[139], u_core.dbg_flat[142] +155] (1 pins)
- fixed (21):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +267] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +105] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +77] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[0].u_eng.autopull, u_core.g_eng[0].u_eng.autopush, u_core.g_eng[0].u_eng.cfg[0][0] +128] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +111] (1 pins)
  - logic [u_core.dbg_flat[95], u_core.dbg_flat[96], u_core.dbg_flat[97] +7] -> [u_core.dbg_flat[16], u_core.dbg_flat[25], u_core.dbg_flat[32] +125] (1 pins)
  - logic [u_core.dbg_flat[99], u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1] +3] -> [u_core.dbg_flat[0], u_core.dbg_flat[20], u_core.dbg_flat[21] +149] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (1 pins)
  - logic [u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11], u_core.g_eng[0].u_eng.acc[12] +31] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +348] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +95] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][6], u_core.g_eng[2].u_eng.rx_mem[1][6], u_core.g_eng[2].u_eng.rx_mem[2][6] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +647] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (1 pins)
  - logic [u_core.g_eng[0].u_eng.acc[0], u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11] +47] -> [u_core.dbg_flat[79], u_core.dbg_flat[80], u_core.dbg_flat[81] +27] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +601] -> [u_core.g_eng[1].u_eng.rx_mem[0][11], u_core.g_eng[1].u_eng.rx_mem[1][11], u_core.g_eng[1].u_eng.rx_mem[2][11] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][15], u_core.g_eng[2].u_eng.rx_mem[1][15], u_core.g_eng[2].u_eng.rx_mem[2][15] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +648] -> [u_core.g_eng[2].u_eng.rx_mem[0][1], u_core.g_eng[2].u_eng.rx_mem[1][1], u_core.g_eng[2].u_eng.rx_mem[2][1] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +600] -> [u_core.g_eng[1].u_eng.rx_mem[0][10], u_core.g_eng[1].u_eng.rx_mem[1][10], u_core.g_eng[1].u_eng.rx_mem[2][10] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +652] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[1][10], u_core.g_eng[2].u_eng.rx_mem[2][10] +1] (1 pins)

**max slew**

- new (8):
  - `h_data[14]` (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +462] -> [u_core.err[14]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +628] -> [-] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +67] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +622] -> [-] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[5]] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +641] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +620] -> [u_core.g_eng[2].u_eng.rx_mem[0][3], u_core.g_eng[2].u_eng.rx_mem[1][3], u_core.g_eng[2].u_eng.rx_mem[2][3] +1] (1 pins) **touches new-only flops**

**max fanout**

- unchanged (15):
  - `h_data[6]` (4 pins)
  - `h_data[14]` (3 pins)
  - `h_data[0]` (3 pins)
  - `h_data[12]` (2 pins)
  - `h_data[4]` (2 pins)
  - `h_data[3]` (2 pins)
  - `h_data[10]` (2 pins)
  - `h_data[8]` (1 pins)
  - `h_data[1]` (1 pins)
  - `h_data[11]` (1 pins)
  - `h_data[7]` (1 pins)
  - `h_data[13]` (1 pins)
  - `h_data[2]` (1 pins)
  - `h_data[9]` (1 pins)
  - `rst_n` (1 pins)
- new (15):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +314] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +61] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[11]` (1 pins)
  - `h_eng[0]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +72] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +200] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[0].u_eng.cfg[3][0], u_core.g_eng[0].u_eng.cfg[3][10], u_core.g_eng[0].u_eng.cfg[3][11] +13] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[5]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[7]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[18]` (1 pins)
- fixed (16):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (3 pins)
  - logic [u_core.g_eng[2].u_eng.tx_mem[0][4], u_core.g_eng[2].u_eng.tx_mem[1][4], u_core.g_eng[2].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +152] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +322] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +105] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +111] (1 pins)
  - `u_core.dbg_flat[60]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +294] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +323] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +72] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +321] (1 pins)
  - `u_core.dbg_flat[150]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - `u_core.dbg_flat[12]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +270] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[181], u_core.dbg_flat[182], u_core.dbg_flat[183] +144] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +60] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (1 pins)

### nom_slow_1p08V_125C

**max cap**

- unchanged (17):
  - `rst_n` (25 pins)
  - `h_data[3]` (11 pins)
  - `h_data[2]` (8 pins)
  - `h_data[4]` (7 pins)
  - `h_data[7]` (7 pins)
  - `h_data[5]` (6 pins)
  - `h_data[1]` (6 pins)
  - `h_data[0]` (6 pins)
  - `h_data[14]` (5 pins)
  - `h_data[6]` (4 pins)
  - `h_data[12]` (4 pins)
  - `h_data[8]` (4 pins)
  - `h_data[11]` (3 pins)
  - `h_data[10]` (3 pins)
  - `h_data[15]` (3 pins)
  - `h_data[9]` (3 pins)
  - `h_data[13]` (2 pins)
- new (126):
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[0][0], u_core.g_eng[0].u_eng.cfg[0][10], u_core.g_eng[0].u_eng.cfg[0][11] +98] (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (5 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[23][0], u_core.g_eng[0].u_eng.imem[23][10], u_core.g_eng[0].u_eng.imem[23][11] +58] (4 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[1].u_eng.autopull, u_core.g_eng[1].u_eng.autopush, u_core.g_eng[1].u_eng.cfg[0][0] +128] (4 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[58], u_core.dbg_flat[59], u_core.dbg_flat[60] +83] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (2 pins)
  - `h_addr[3]` (2 pins)
  - `h_eng[0]` (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[21][0], u_core.g_eng[0].u_eng.imem[21][10], u_core.g_eng[0].u_eng.imem[21][11] +61] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +107] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.err[0], u_core.err[10], u_core.err[12] +100] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1], u_core.g_eng[0].u_eng.cfg[9][2] +63] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +112] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[24][0], u_core.g_eng[0].u_eng.imem[24][10], u_core.g_eng[0].u_eng.imem[24][11] +53] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +109] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +549] -> [u_core.dbg_flat[53], u_core.g_eng[0].u_eng.rx_mem[0][0], u_core.g_eng[0].u_eng.rx_mem[1][0] +2] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +581] -> [u_core.dbg_flat[57], u_core.g_eng[0].u_eng.rx_mem[0][4], u_core.g_eng[0].u_eng.rx_mem[1][4] +2] (1 pins) **touches new-only flops**
  - logic [-] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - logic [u_core.dbg_flat[348], u_core.dbg_flat[349], u_core.dbg_flat[350] +10] -> [u_core.dbg_flat[268], u_core.dbg_flat[269], u_core.dbg_flat[284] +124] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +112] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.pins_in[2]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +620] -> [u_core.g_eng[2].u_eng.rx_mem[0][3], u_core.g_eng[2].u_eng.rx_mem[1][3], u_core.g_eng[2].u_eng.rx_mem[2][3] +1] (1 pins) **touches new-only flops**
  - `u_core.e_out_val[53]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +641] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][15], u_core.g_eng[0].u_eng.tx_mem[1][15], u_core.g_eng[0].u_eng.tx_mem[2][15] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +98] (1 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +221] (1 pins)
  - `u_core.e_oe_val[59]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +61] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +295] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +585] -> [u_core.dbg_flat[58], u_core.dbg_flat[89], u_core.e_out_own[5] +5] (1 pins) **touches new-only flops**
  - logic [h_eng[0], h_eng[1], h_eng[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +326] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[5]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +638] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (1 pins) **touches new-only flops**
  - logic [u_core.dbg_flat[357], u_core.dbg_flat[358], u_core.dbg_flat[359]] -> [u_core.dbg_flat[357], u_core.err[2], u_core.g_eng[2].u_eng.tx_mem[0][0] +65] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +595] -> [u_core.dbg_flat[61], u_core.dbg_flat[92], u_core.e_oe_own[16] +10] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[15]` (1 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[6][0], u_core.g_eng[0].u_eng.cfg[6][1], u_core.g_eng[0].u_eng.cfg[6][2] +78] (1 pins)
  - `u_core.allow_eff[40]` (1 pins)
  - `u_core.allow_eff[42]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][4], u_core.g_eng[0].u_eng.tx_mem[1][4], u_core.g_eng[0].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +65] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[1]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +589] -> [u_core.e_oe_own[17], u_core.e_oe_val[17], u_core.e_out_own[17] +2] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[12]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +462] -> [u_core.err[14]] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +613] -> [u_core.dbg_flat[188], u_core.dbg_flat[219], u_core.g_eng[1].u_eng.rx_mem[0][7] +3] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +413] -> [u_core.dbg_flat[104], u_core.dbg_flat[105], u_core.dbg_flat[106] +64] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][2], u_core.g_eng[2].u_eng.rx_mem[1][2], u_core.g_eng[2].u_eng.rx_mem[2][2] +1] (1 pins) **touches new-only flops**
  - `u_core.e_out_val[57]` (1 pins)
  - `u_core.e_oe_own[58]` (1 pins)
  - `u_core.dbg_flat[278]` (1 pins)
  - `u_core.e_out_val[48]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[53], u_core.dbg_flat[54], u_core.dbg_flat[55] +53] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][13], u_core.g_eng[0].u_eng.tx_mem[1][13], u_core.g_eng[0].u_eng.tx_mem[2][13] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +92] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][12], u_core.g_eng[0].u_eng.tx_mem[1][12], u_core.g_eng[0].u_eng.tx_mem[2][12] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +89] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][14], u_core.g_eng[0].u_eng.tx_mem[1][14], u_core.g_eng[0].u_eng.tx_mem[2][14] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +95] (1 pins)
  - `u_core.e_out_val[45]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[13]` (1 pins)
  - `u_core.e_out_val[51]` (1 pins)
  - `u_core.g_eng[2].u_eng.rx_rd[1]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +61] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][6], u_core.g_eng[0].u_eng.tx_mem[1][6], u_core.g_eng[0].u_eng.tx_mem[2][6] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +71] (1 pins)
  - `u_core.g_eng[1].u_eng.en` (1 pins)
  - `u_core.g_eng[2].u_eng.irq` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[6]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +6] -> [u_core.g_eng[0].u_eng.autopull, u_core.g_eng[0].u_eng.autopush, u_core.g_eng[0].u_eng.cfg[0][0] +390] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +628] -> [-] (1 pins)
  - `u_core.dbg_flat[53]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[2].u_eng.imem[13][0], u_core.g_eng[2].u_eng.imem[13][10], u_core.g_eng[2].u_eng.imem[13][11] +13] (1 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[101], u_core.dbg_flat[102] +313] (1 pins)
  - `u_core.e_oe_own[54]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[19][0], u_core.g_eng[0].u_eng.imem[19][10], u_core.g_eng[0].u_eng.imem[19][11] +61] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +1031] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[15]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +67] (1 pins)
  - `h_eng[1]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][7], u_core.g_eng[0].u_eng.tx_mem[1][7], u_core.g_eng[0].u_eng.tx_mem[2][7] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +74] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[0]` (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][10], u_core.g_eng[0].u_eng.tx_mem[1][10], u_core.g_eng[0].u_eng.tx_mem[2][10] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +83] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][9], u_core.g_eng[0].u_eng.tx_mem[1][9], u_core.g_eng[0].u_eng.tx_mem[2][9] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +80] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +314] -> [u_core.dbg_flat[60], u_core.dbg_flat[61], u_core.dbg_flat[62] +95] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][0], u_core.g_eng[0].u_eng.tx_mem[1][0], u_core.g_eng[0].u_eng.tx_mem[2][0] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[21], u_core.dbg_flat[37] +49] (1 pins)
  - `u_core.e_oe_own[56]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +1] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +201] (1 pins)
  - `u_core.allow_eff[41]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[11]` (1 pins) **touches new-only flops**
  - `u_core.e_oe_own[52]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[12]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[7]` (1 pins) **touches new-only flops**
  - logic [h_eng[0], h_eng[1], h_eng[2] +1] -> [u_spi.rd_latch[12], u_spi.rd_latch[14], u_spi.rd_latch[15] +5] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +13] -> [-] (1 pins)
  - `u_core.allow_eff[37]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[5]] (1 pins)
  - `u_core.dbg_flat[256]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[13]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +622] -> [-] (1 pins)
  - `u_core.e_oe_val[53]` (1 pins)
  - logic [h_addr[3], u_core.dbg_flat[359], u_core.g_eng[0].u_eng.ts[10]] -> [u_spi.rd_latch[10]] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[3]` (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][5], u_core.g_eng[0].u_eng.tx_mem[1][5], u_core.g_eng[0].u_eng.tx_mem[2][5] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[1] +68] (1 pins)
  - `u_core.dbg_flat[60]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[4]` (1 pins) **touches new-only flops**
  - logic [u_core.presc_q[0], u_core.presc_q[1], u_core.presc_q[2] +13] -> [u_core.g_eng[0].u_eng.ts[0], u_core.g_eng[0].u_eng.ts[10], u_core.g_eng[0].u_eng.ts[11] +21] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][2], u_core.g_eng[0].u_eng.tx_mem[1][2], u_core.g_eng[0].u_eng.tx_mem[2][2] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +57] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][1], u_core.g_eng[0].u_eng.tx_mem[1][1], u_core.g_eng[0].u_eng.tx_mem[2][1] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +53] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[2].u_eng.imem[20][0], u_core.g_eng[2].u_eng.imem[20][10], u_core.g_eng[2].u_eng.imem[20][11] +13] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +18] -> [u_spi.rd_latch[12]] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +10] -> [u_spi.rd_latch[8]] (1 pins)
  - `u_core.g_eng[0].u_eng.irq` (1 pins)
  - `u_core.dbg_flat[263]` (1 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[212] +62] -> [u_spi.rd_latch[0]] (1 pins)
  - `u_core.flags[3]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][11], u_core.g_eng[0].u_eng.tx_mem[1][11], u_core.g_eng[0].u_eng.tx_mem[2][11] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +86] (1 pins)
  - `u_core.e_out_own[56]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][8], u_core.g_eng[0].u_eng.tx_mem[1][8], u_core.g_eng[0].u_eng.tx_mem[2][8] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +77] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[2]` (1 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[16][0], u_core.g_eng[0].u_eng.imem[16][10], u_core.g_eng[0].u_eng.imem[16][11] +53] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[8]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[6]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +323] (1 pins)
- fixed (21):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +267] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +105] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +77] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[0].u_eng.autopull, u_core.g_eng[0].u_eng.autopush, u_core.g_eng[0].u_eng.cfg[0][0] +128] (1 pins)
  - logic [u_core.dbg_flat[95], u_core.dbg_flat[96], u_core.dbg_flat[97] +7] -> [u_core.dbg_flat[16], u_core.dbg_flat[25], u_core.dbg_flat[32] +125] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +111] (1 pins)
  - logic [u_core.dbg_flat[99], u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1] +3] -> [u_core.dbg_flat[0], u_core.dbg_flat[20], u_core.dbg_flat[21] +149] (1 pins)
  - logic [u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11], u_core.g_eng[0].u_eng.acc[12] +31] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +348] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][6], u_core.g_eng[2].u_eng.rx_mem[1][6], u_core.g_eng[2].u_eng.rx_mem[2][6] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +647] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +95] (1 pins)
  - logic [u_core.g_eng[0].u_eng.acc[0], u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11] +47] -> [u_core.dbg_flat[79], u_core.dbg_flat[80], u_core.dbg_flat[81] +27] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +601] -> [u_core.g_eng[1].u_eng.rx_mem[0][11], u_core.g_eng[1].u_eng.rx_mem[1][11], u_core.g_eng[1].u_eng.rx_mem[2][11] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][15], u_core.g_eng[2].u_eng.rx_mem[1][15], u_core.g_eng[2].u_eng.rx_mem[2][15] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +648] -> [u_core.g_eng[2].u_eng.rx_mem[0][1], u_core.g_eng[2].u_eng.rx_mem[1][1], u_core.g_eng[2].u_eng.rx_mem[2][1] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +600] -> [u_core.g_eng[1].u_eng.rx_mem[0][10], u_core.g_eng[1].u_eng.rx_mem[1][10], u_core.g_eng[1].u_eng.rx_mem[2][10] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +652] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[1][10], u_core.g_eng[2].u_eng.rx_mem[2][10] +1] (1 pins)

**max slew**

- unchanged (10):
  - `rst_n` (27 pins)
  - `h_data[8]` (26 pins)
  - `h_data[0]` (22 pins)
  - `h_data[1]` (21 pins)
  - `h_data[10]` (19 pins)
  - `h_data[4]` (18 pins)
  - `h_data[3]` (18 pins)
  - `h_data[11]` (14 pins)
  - `h_data[2]` (12 pins)
  - `h_data[12]` (11 pins)
- new (109):
  - `h_data[14]` (34 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[0][0], u_core.g_eng[0].u_eng.cfg[0][10], u_core.g_eng[0].u_eng.cfg[0][11] +98] (31 pins)
  - `h_data[5]` (20 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[23][0], u_core.g_eng[0].u_eng.imem[23][10], u_core.g_eng[0].u_eng.imem[23][11] +58] (18 pins)
  - `h_data[7]` (17 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (16 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (14 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (13 pins)
  - `h_data[6]` (11 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (10 pins)
  - `h_data[9]` (10 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (9 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.err[0], u_core.err[10], u_core.err[12] +100] (9 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +112] (9 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[24][0], u_core.g_eng[0].u_eng.imem[24][10], u_core.g_eng[0].u_eng.imem[24][11] +53] (9 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +109] (9 pins)
  - `u_core.g_eng[0].u_eng.pins_in[2]` (9 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +61] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +295] (9 pins)
  - logic [h_eng[0], h_eng[1], h_eng[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +326] (9 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +107] (8 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[58], u_core.dbg_flat[59], u_core.dbg_flat[60] +83] (8 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1], u_core.g_eng[0].u_eng.cfg[9][2] +63] (8 pins)
  - `h_data[13]` (8 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +112] (8 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[1].u_eng.autopull, u_core.g_eng[1].u_eng.autopush, u_core.g_eng[1].u_eng.cfg[0][0] +128] (8 pins)
  - `h_addr[3]` (8 pins)
  - `u_core.g_eng[0].u_eng.ts[5]` (6 pins) **touches new-only flops**
  - logic [u_core.dbg_flat[357], u_core.dbg_flat[358], u_core.dbg_flat[359]] -> [u_core.dbg_flat[357], u_core.err[2], u_core.g_eng[2].u_eng.tx_mem[0][0] +65] (6 pins)
  - logic [u_core.dbg_flat[348], u_core.dbg_flat[349], u_core.dbg_flat[350] +10] -> [u_core.dbg_flat[268], u_core.dbg_flat[269], u_core.dbg_flat[284] +124] (4 pins)
  - `u_core.e_out_val[53]` (4 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][15], u_core.g_eng[0].u_eng.tx_mem[1][15], u_core.g_eng[0].u_eng.tx_mem[2][15] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +98] (4 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +221] (4 pins)
  - `u_core.e_oe_val[59]` (4 pins)
  - `h_data[15]` (4 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +585] -> [u_core.dbg_flat[58], u_core.dbg_flat[89], u_core.e_out_own[5] +5] (4 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (4 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +589] -> [u_core.e_oe_own[17], u_core.e_oe_val[17], u_core.e_out_own[17] +2] (3 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +640] -> [-] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][2], u_core.g_eng[2].u_eng.rx_mem[1][2], u_core.g_eng[2].u_eng.rx_mem[2][2] +1] (3 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +413] -> [u_core.dbg_flat[104], u_core.dbg_flat[105], u_core.dbg_flat[106] +64] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[53], u_core.dbg_flat[54], u_core.dbg_flat[55] +53] (3 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[214] +56] -> [u_spi.rd_latch[2]] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[54], u_core.dbg_flat[55], u_core.dbg_flat[57] +77] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +386] -> [u_core.dbg_flat[229], u_core.dbg_flat[230], u_core.dbg_flat[231] +67] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +581] -> [u_core.dbg_flat[57], u_core.g_eng[0].u_eng.rx_mem[0][4], u_core.g_eng[0].u_eng.rx_mem[1][4] +2] (3 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +49] -> [u_spi.rd_latch[13]] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +549] -> [u_core.dbg_flat[53], u_core.g_eng[0].u_eng.rx_mem[0][0], u_core.g_eng[0].u_eng.rx_mem[1][0] +2] (3 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_spi.rd_latch[4]] (3 pins)
  - logic [h_eng[0], h_eng[1], h_eng[2] +27] -> [u_spi.rd_latch[8]] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +583] -> [u_core.dbg_flat[216]] (3 pins) **touches new-only flops**
  - logic [u_core.allow_eff[30], u_core.e_out_own[45]] -> [u_core.conf_q[0], u_core.sync1[5]] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +638] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (3 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +611] -> [u_core.g_eng[1].u_eng.rx_mem[0][14], u_core.g_eng[1].u_eng.rx_mem[1][14], u_core.g_eng[1].u_eng.rx_mem[2][14] +1] (3 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[6][0], u_core.g_eng[0].u_eng.cfg[6][1], u_core.g_eng[0].u_eng.cfg[6][2] +78] (3 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +69] -> [u_spi.rd_latch[6]] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +628] -> [-] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +462] -> [u_core.err[14]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +67] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +622] -> [-] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[5]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +620] -> [u_core.g_eng[2].u_eng.rx_mem[0][3], u_core.g_eng[2].u_eng.rx_mem[1][3], u_core.g_eng[2].u_eng.rx_mem[2][3] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +641] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +611] -> [u_core.e_oe_own[36], u_core.e_oe_val[36], u_core.e_out_own[36] +2] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +617] -> [u_core.e_out_own[29], u_core.e_out_val[29], u_core.err[13]] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +618] -> [u_core.e_oe_own[39], u_core.e_oe_val[39], u_core.e_out_own[39] +2] (2 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +15] -> [u_spi.rd_latch[15]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +525] -> [u_core.dbg_flat[82]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +491] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[0][11] +61] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +13] -> [-] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[336], u_core.e_oe_val[52], u_core.e_oe_val[53] +21] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +18] -> [u_spi.rd_latch[12]] (2 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[212] +62] -> [u_spi.rd_latch[0]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +414] -> [u_core.dbg_flat[60], u_core.e_out_own[7], u_core.e_out_val[7] +5] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_spi.rd_latch[0]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +9] -> [u_core.dbg_flat[0], u_core.dbg_flat[101], u_core.dbg_flat[102] +314] (2 pins)
  - logic [h_addr[3], u_core.dbg_flat[357], u_core.g_eng[0].u_eng.ts[8]] -> [u_spi.rd_latch[8]] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +613] -> [u_core.e_out_own[27], u_core.e_out_val[27], u_core.err[13]] (2 pins) **touches new-only flops**
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[217] +47] -> [u_spi.rd_latch[5]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +42] -> [u_core.dbg_flat[80]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[339], u_core.e_oe_own[52], u_core.e_oe_own[53] +45] (2 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[213] +59] -> [u_spi.rd_latch[1]] (2 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[222] +32] -> [u_spi.rd_latch[10]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +525] -> [u_core.dbg_flat[81]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +611] -> [u_core.e_out_own[28], u_core.e_out_val[28], u_core.err[13]] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[53], u_core.dbg_flat[54], u_core.dbg_flat[55] +99] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +617] -> [u_core.e_oe_own[19], u_core.e_oe_val[19], u_core.e_out_own[19] +2] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +597] -> [u_core.g_eng[0].u_eng.rx_mem[0][6], u_core.g_eng[0].u_eng.rx_mem[1][6], u_core.g_eng[0].u_eng.rx_mem[2][6] +1] (2 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[1]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +589] -> [u_core.g_eng[0].u_eng.rx_mem[0][5], u_core.g_eng[0].u_eng.rx_mem[1][5], u_core.g_eng[0].u_eng.rx_mem[2][5] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +217] -> [u_core.err[10]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +318] -> [u_core.dbg_flat[56], u_core.dbg_flat[57], u_core.dbg_flat[58] +123] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (2 pins)
  - logic [-] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +597] -> [u_core.e_oe_own[37], u_core.e_oe_val[37], u_core.e_out_own[37] +2] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +884] -> [u_core.flags[2]] (2 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[221] +35] -> [u_spi.rd_latch[9]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +615] -> [u_core.g_eng[0].u_eng.rx_mem[0][15], u_core.g_eng[0].u_eng.rx_mem[1][15], u_core.g_eng[0].u_eng.rx_mem[2][15] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +557] -> [u_core.g_eng[0].u_eng.rx_mem[0][1], u_core.g_eng[0].u_eng.rx_mem[1][1], u_core.g_eng[0].u_eng.rx_mem[2][1] +1] (2 pins) **touches new-only flops**
  - logic [u_core.allow_eff[38], u_core.e_out_own[53]] -> [u_core.conf_q[8], uio_out[1]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +595] -> [u_core.dbg_flat[61], u_core.dbg_flat[92], u_core.e_oe_own[16] +10] (2 pins) **touches new-only flops**
  - `h_eng[0]` (2 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][4], u_core.g_eng[0].u_eng.tx_mem[1][4], u_core.g_eng[0].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +65] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[2]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +8] -> [u_core.err[7]] (2 pins)
  - `u_core.g_eng[0].u_eng.ts[15]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +638] -> [u_core.dbg_flat[181]] (1 pins) **touches new-only flops**
- fixed (32):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +648] -> [u_core.g_eng[2].u_eng.rx_mem[0][1], u_core.g_eng[2].u_eng.rx_mem[1][1], u_core.g_eng[2].u_eng.rx_mem[2][1] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][6], u_core.g_eng[2].u_eng.rx_mem[1][6], u_core.g_eng[2].u_eng.rx_mem[2][6] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +601] -> [u_core.g_eng[1].u_eng.rx_mem[0][11], u_core.g_eng[1].u_eng.rx_mem[1][11], u_core.g_eng[1].u_eng.rx_mem[2][11] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][15], u_core.g_eng[2].u_eng.rx_mem[1][15], u_core.g_eng[2].u_eng.rx_mem[2][15] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +627] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +600] -> [u_core.g_eng[1].u_eng.rx_mem[0][10], u_core.g_eng[1].u_eng.rx_mem[1][10], u_core.g_eng[1].u_eng.rx_mem[2][10] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[1][10], u_core.g_eng[2].u_eng.rx_mem[2][10] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +590] -> [u_core.g_eng[1].u_eng.rx_mem[0][6], u_core.g_eng[1].u_eng.rx_mem[1][6], u_core.g_eng[1].u_eng.rx_mem[2][6] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][11], u_core.g_eng[2].u_eng.rx_mem[1][11], u_core.g_eng[2].u_eng.rx_mem[2][11] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +637] -> [u_core.g_eng[2].u_eng.rx_mem[0][14], u_core.g_eng[2].u_eng.rx_mem[1][14], u_core.g_eng[2].u_eng.rx_mem[2][14] +1] (3 pins)
  - logic [u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11], u_core.g_eng[0].u_eng.acc[12] +31] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +348] (3 pins)
  - `uo_out[2]` (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +603] -> [u_core.g_eng[1].u_eng.rx_mem[0][13], u_core.g_eng[1].u_eng.rx_mem[1][13], u_core.g_eng[1].u_eng.rx_mem[2][13] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +598] -> [u_core.g_eng[1].u_eng.rx_mem[0][8], u_core.g_eng[1].u_eng.rx_mem[1][8], u_core.g_eng[1].u_eng.rx_mem[2][8] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +562] -> [u_core.g_eng[1].u_eng.rx_mem[0][2], u_core.g_eng[1].u_eng.rx_mem[1][2], u_core.g_eng[1].u_eng.rx_mem[2][2] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +633] -> [u_core.g_eng[2].u_eng.rx_mem[0][9], u_core.g_eng[2].u_eng.rx_mem[1][9], u_core.g_eng[2].u_eng.rx_mem[2][9] +1] (3 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +53] -> [u_spi.rd_latch[10]] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +576] -> [u_core.g_eng[1].u_eng.rx_mem[0][4], u_core.g_eng[1].u_eng.rx_mem[1][4], u_core.g_eng[1].u_eng.rx_mem[2][4] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +583] -> [u_core.g_eng[1].u_eng.rx_mem[0][5], u_core.g_eng[1].u_eng.rx_mem[1][5], u_core.g_eng[1].u_eng.rx_mem[2][5] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +599] -> [u_core.g_eng[1].u_eng.rx_mem[0][9], u_core.g_eng[1].u_eng.rx_mem[1][9], u_core.g_eng[1].u_eng.rx_mem[2][9] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +602] -> [u_core.g_eng[1].u_eng.rx_mem[0][12], u_core.g_eng[1].u_eng.rx_mem[1][12], u_core.g_eng[1].u_eng.rx_mem[2][12] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +605] -> [u_core.g_eng[1].u_eng.rx_mem[0][15], u_core.g_eng[1].u_eng.rx_mem[1][15], u_core.g_eng[1].u_eng.rx_mem[2][15] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +55] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +603] -> [u_core.g_eng[1].u_eng.rx_mem[0][14], u_core.g_eng[1].u_eng.rx_mem[1][14], u_core.g_eng[1].u_eng.rx_mem[2][14] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +555] -> [u_core.g_eng[1].u_eng.rx_mem[0][1], u_core.g_eng[1].u_eng.rx_mem[1][1], u_core.g_eng[1].u_eng.rx_mem[2][1] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +548] -> [u_core.g_eng[1].u_eng.rx_mem[0][0], u_core.g_eng[1].u_eng.rx_mem[1][0], u_core.g_eng[1].u_eng.rx_mem[2][0] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +569] -> [u_core.g_eng[1].u_eng.rx_mem[0][3], u_core.g_eng[1].u_eng.rx_mem[1][3], u_core.g_eng[1].u_eng.rx_mem[2][3] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +639] -> [u_core.g_eng[2].u_eng.rx_mem[0][13], u_core.g_eng[2].u_eng.rx_mem[1][13], u_core.g_eng[2].u_eng.rx_mem[2][13] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +597] -> [u_core.g_eng[1].u_eng.rx_mem[0][7], u_core.g_eng[1].u_eng.rx_mem[1][7], u_core.g_eng[1].u_eng.rx_mem[2][7] +1] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +272] -> [u_core.err[9]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (2 pins)

**max fanout**

- unchanged (15):
  - `h_data[6]` (4 pins)
  - `h_data[14]` (3 pins)
  - `h_data[0]` (3 pins)
  - `h_data[12]` (2 pins)
  - `h_data[4]` (2 pins)
  - `h_data[3]` (2 pins)
  - `h_data[10]` (2 pins)
  - `h_data[8]` (1 pins)
  - `h_data[1]` (1 pins)
  - `h_data[11]` (1 pins)
  - `h_data[7]` (1 pins)
  - `h_data[13]` (1 pins)
  - `h_data[2]` (1 pins)
  - `h_data[9]` (1 pins)
  - `rst_n` (1 pins)
- new (15):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +314] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +61] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[11]` (1 pins)
  - `h_eng[0]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +72] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +200] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[0].u_eng.cfg[3][0], u_core.g_eng[0].u_eng.cfg[3][10], u_core.g_eng[0].u_eng.cfg[3][11] +13] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[5]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[7]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[18]` (1 pins)
- fixed (16):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (3 pins)
  - logic [u_core.g_eng[2].u_eng.tx_mem[0][4], u_core.g_eng[2].u_eng.tx_mem[1][4], u_core.g_eng[2].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +152] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +322] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +105] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +111] (1 pins)
  - `u_core.dbg_flat[60]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +294] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +323] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +72] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +321] (1 pins)
  - `u_core.dbg_flat[150]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - `u_core.dbg_flat[12]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +270] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[181], u_core.dbg_flat[182], u_core.dbg_flat[183] +144] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +60] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (1 pins)

### nom_typ_1p20V_25C

**max cap**

- unchanged (17):
  - `rst_n` (25 pins)
  - `h_data[3]` (11 pins)
  - `h_data[2]` (8 pins)
  - `h_data[4]` (7 pins)
  - `h_data[7]` (7 pins)
  - `h_data[5]` (6 pins)
  - `h_data[1]` (6 pins)
  - `h_data[0]` (6 pins)
  - `h_data[14]` (5 pins)
  - `h_data[6]` (4 pins)
  - `h_data[12]` (4 pins)
  - `h_data[8]` (4 pins)
  - `h_data[11]` (3 pins)
  - `h_data[10]` (3 pins)
  - `h_data[15]` (3 pins)
  - `h_data[9]` (3 pins)
  - `h_data[13]` (2 pins)
- new (126):
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[0][0], u_core.g_eng[0].u_eng.cfg[0][10], u_core.g_eng[0].u_eng.cfg[0][11] +98] (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (5 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (5 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[23][0], u_core.g_eng[0].u_eng.imem[23][10], u_core.g_eng[0].u_eng.imem[23][11] +58] (4 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[1].u_eng.autopull, u_core.g_eng[1].u_eng.autopush, u_core.g_eng[1].u_eng.cfg[0][0] +128] (4 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[58], u_core.dbg_flat[59], u_core.dbg_flat[60] +83] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (2 pins)
  - `h_addr[3]` (2 pins)
  - `h_eng[0]` (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[21][0], u_core.g_eng[0].u_eng.imem[21][10], u_core.g_eng[0].u_eng.imem[21][11] +61] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +107] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.err[0], u_core.err[10], u_core.err[12] +100] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1], u_core.g_eng[0].u_eng.cfg[9][2] +63] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +112] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[24][0], u_core.g_eng[0].u_eng.imem[24][10], u_core.g_eng[0].u_eng.imem[24][11] +53] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +109] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +549] -> [u_core.dbg_flat[53], u_core.g_eng[0].u_eng.rx_mem[0][0], u_core.g_eng[0].u_eng.rx_mem[1][0] +2] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +581] -> [u_core.dbg_flat[57], u_core.g_eng[0].u_eng.rx_mem[0][4], u_core.g_eng[0].u_eng.rx_mem[1][4] +2] (1 pins) **touches new-only flops**
  - logic [-] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - logic [u_core.dbg_flat[348], u_core.dbg_flat[349], u_core.dbg_flat[350] +10] -> [u_core.dbg_flat[268], u_core.dbg_flat[269], u_core.dbg_flat[284] +124] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +112] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.pins_in[2]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +620] -> [u_core.g_eng[2].u_eng.rx_mem[0][3], u_core.g_eng[2].u_eng.rx_mem[1][3], u_core.g_eng[2].u_eng.rx_mem[2][3] +1] (1 pins) **touches new-only flops**
  - `u_core.e_out_val[53]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +641] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][15], u_core.g_eng[0].u_eng.tx_mem[1][15], u_core.g_eng[0].u_eng.tx_mem[2][15] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +98] (1 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +221] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +61] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +295] (1 pins)
  - `u_core.e_oe_val[59]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +585] -> [u_core.dbg_flat[58], u_core.dbg_flat[89], u_core.e_out_own[5] +5] (1 pins) **touches new-only flops**
  - logic [h_eng[0], h_eng[1], h_eng[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +326] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[5]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +638] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (1 pins) **touches new-only flops**
  - logic [u_core.dbg_flat[357], u_core.dbg_flat[358], u_core.dbg_flat[359]] -> [u_core.dbg_flat[357], u_core.err[2], u_core.g_eng[2].u_eng.tx_mem[0][0] +65] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +595] -> [u_core.dbg_flat[61], u_core.dbg_flat[92], u_core.e_oe_own[16] +10] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[15]` (1 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[6][0], u_core.g_eng[0].u_eng.cfg[6][1], u_core.g_eng[0].u_eng.cfg[6][2] +78] (1 pins)
  - `u_core.allow_eff[40]` (1 pins)
  - `u_core.allow_eff[42]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][4], u_core.g_eng[0].u_eng.tx_mem[1][4], u_core.g_eng[0].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +65] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[1]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +589] -> [u_core.e_oe_own[17], u_core.e_oe_val[17], u_core.e_out_own[17] +2] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[12]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +462] -> [u_core.err[14]] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +613] -> [u_core.dbg_flat[188], u_core.dbg_flat[219], u_core.g_eng[1].u_eng.rx_mem[0][7] +3] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +413] -> [u_core.dbg_flat[104], u_core.dbg_flat[105], u_core.dbg_flat[106] +64] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][2], u_core.g_eng[2].u_eng.rx_mem[1][2], u_core.g_eng[2].u_eng.rx_mem[2][2] +1] (1 pins) **touches new-only flops**
  - `u_core.e_out_val[57]` (1 pins)
  - `u_core.dbg_flat[278]` (1 pins)
  - `u_core.e_oe_own[58]` (1 pins)
  - `u_core.e_out_val[48]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[53], u_core.dbg_flat[54], u_core.dbg_flat[55] +53] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][13], u_core.g_eng[0].u_eng.tx_mem[1][13], u_core.g_eng[0].u_eng.tx_mem[2][13] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +92] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][12], u_core.g_eng[0].u_eng.tx_mem[1][12], u_core.g_eng[0].u_eng.tx_mem[2][12] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +89] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][14], u_core.g_eng[0].u_eng.tx_mem[1][14], u_core.g_eng[0].u_eng.tx_mem[2][14] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +95] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[13]` (1 pins)
  - `u_core.e_out_val[45]` (1 pins)
  - `u_core.e_out_val[51]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +61] (1 pins)
  - `u_core.g_eng[2].u_eng.rx_rd[1]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][6], u_core.g_eng[0].u_eng.tx_mem[1][6], u_core.g_eng[0].u_eng.tx_mem[2][6] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +71] (1 pins)
  - `u_core.g_eng[1].u_eng.en` (1 pins)
  - `u_core.g_eng[2].u_eng.irq` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[6]` (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +6] -> [u_core.g_eng[0].u_eng.autopull, u_core.g_eng[0].u_eng.autopush, u_core.g_eng[0].u_eng.cfg[0][0] +390] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[2].u_eng.imem[13][0], u_core.g_eng[2].u_eng.imem[13][10], u_core.g_eng[2].u_eng.imem[13][11] +13] (1 pins)
  - `u_core.dbg_flat[53]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +628] -> [-] (1 pins)
  - logic [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103]] -> [u_core.dbg_flat[0], u_core.dbg_flat[101], u_core.dbg_flat[102] +313] (1 pins)
  - `u_core.e_oe_own[54]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[19][0], u_core.g_eng[0].u_eng.imem[19][10], u_core.g_eng[0].u_eng.imem[19][11] +61] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +2] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +1031] (1 pins)
  - `h_eng[1]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[15]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +67] (1 pins)
  - `u_core.g_eng[0].u_eng.ts[0]` (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][7], u_core.g_eng[0].u_eng.tx_mem[1][7], u_core.g_eng[0].u_eng.tx_mem[2][7] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +74] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][10], u_core.g_eng[0].u_eng.tx_mem[1][10], u_core.g_eng[0].u_eng.tx_mem[2][10] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +83] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][9], u_core.g_eng[0].u_eng.tx_mem[1][9], u_core.g_eng[0].u_eng.tx_mem[2][9] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +80] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +314] -> [u_core.dbg_flat[60], u_core.dbg_flat[61], u_core.dbg_flat[62] +95] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][0], u_core.g_eng[0].u_eng.tx_mem[1][0], u_core.g_eng[0].u_eng.tx_mem[2][0] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[21], u_core.dbg_flat[37] +49] (1 pins)
  - `u_core.e_oe_own[56]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +1] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +201] (1 pins)
  - `u_core.allow_eff[41]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[11]` (1 pins) **touches new-only flops**
  - `u_core.e_oe_own[52]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[7]` (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.pins_in[12]` (1 pins)
  - logic [h_eng[0], h_eng[1], h_eng[2] +1] -> [u_spi.rd_latch[12], u_spi.rd_latch[14], u_spi.rd_latch[15] +5] (1 pins)
  - `u_core.dbg_flat[256]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +13] -> [-] (1 pins)
  - `u_core.allow_eff[37]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[13]` (1 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[5]] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (1 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +622] -> [-] (1 pins)
  - `u_core.e_oe_val[53]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[3]` (1 pins) **touches new-only flops**
  - logic [h_addr[3], u_core.dbg_flat[359], u_core.g_eng[0].u_eng.ts[10]] -> [u_spi.rd_latch[10]] (1 pins) **touches new-only flops**
  - `u_core.g_eng[0].u_eng.ts[4]` (1 pins) **touches new-only flops**
  - `u_core.dbg_flat[60]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][5], u_core.g_eng[0].u_eng.tx_mem[1][5], u_core.g_eng[0].u_eng.tx_mem[2][5] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[1] +68] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[2].u_eng.imem[20][0], u_core.g_eng[2].u_eng.imem[20][10], u_core.g_eng[2].u_eng.imem[20][11] +13] (1 pins)
  - logic [u_core.presc_q[0], u_core.presc_q[1], u_core.presc_q[2] +13] -> [u_core.g_eng[0].u_eng.ts[0], u_core.g_eng[0].u_eng.ts[10], u_core.g_eng[0].u_eng.ts[11] +21] (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][2], u_core.g_eng[0].u_eng.tx_mem[1][2], u_core.g_eng[0].u_eng.tx_mem[2][2] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +57] (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][1], u_core.g_eng[0].u_eng.tx_mem[1][1], u_core.g_eng[0].u_eng.tx_mem[2][1] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[1], u_core.dbg_flat[21] +53] (1 pins)
  - `u_core.dbg_flat[263]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +10] -> [u_spi.rd_latch[8]] (1 pins)
  - `u_core.g_eng[0].u_eng.irq` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +18] -> [u_spi.rd_latch[12]] (1 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[212] +62] -> [u_spi.rd_latch[0]] (1 pins)
  - `u_core.flags[3]` (1 pins)
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][11], u_core.g_eng[0].u_eng.tx_mem[1][11], u_core.g_eng[0].u_eng.tx_mem[2][11] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +86] (1 pins)
  - `u_core.e_out_own[56]` (1 pins)
  - `u_core.g_eng[0].u_eng.ts[2]` (1 pins) **touches new-only flops**
  - logic [u_core.g_eng[0].u_eng.tx_mem[0][8], u_core.g_eng[0].u_eng.tx_mem[1][8], u_core.g_eng[0].u_eng.tx_mem[2][8] +1] -> [u_core.dbg_flat[0], u_core.dbg_flat[10], u_core.dbg_flat[11] +77] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +323] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[6]` (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[16][0], u_core.g_eng[0].u_eng.imem[16][10], u_core.g_eng[0].u_eng.imem[16][11] +53] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[8]` (1 pins)
- fixed (21):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +267] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +105] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[1][0], u_core.g_eng[0].u_eng.cfg[1][1], u_core.g_eng[0].u_eng.cfg[1][2] +77] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[0].u_eng.autopull, u_core.g_eng[0].u_eng.autopush, u_core.g_eng[0].u_eng.cfg[0][0] +128] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +111] (1 pins)
  - logic [u_core.dbg_flat[95], u_core.dbg_flat[96], u_core.dbg_flat[97] +7] -> [u_core.dbg_flat[16], u_core.dbg_flat[25], u_core.dbg_flat[32] +125] (1 pins)
  - logic [u_core.dbg_flat[99], u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1] +3] -> [u_core.dbg_flat[0], u_core.dbg_flat[20], u_core.dbg_flat[21] +149] (1 pins)
  - logic [u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11], u_core.g_eng[0].u_eng.acc[12] +31] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +348] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +95] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][6], u_core.g_eng[2].u_eng.rx_mem[1][6], u_core.g_eng[2].u_eng.rx_mem[2][6] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +647] -> [u_core.g_eng[2].u_eng.rx_mem[0][4], u_core.g_eng[2].u_eng.rx_mem[1][4], u_core.g_eng[2].u_eng.rx_mem[2][4] +1] (1 pins)
  - logic [u_core.g_eng[0].u_eng.acc[0], u_core.g_eng[0].u_eng.acc[10], u_core.g_eng[0].u_eng.acc[11] +47] -> [u_core.dbg_flat[79], u_core.dbg_flat[80], u_core.dbg_flat[81] +27] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +601] -> [u_core.g_eng[1].u_eng.rx_mem[0][11], u_core.g_eng[1].u_eng.rx_mem[1][11], u_core.g_eng[1].u_eng.rx_mem[2][11] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][15], u_core.g_eng[2].u_eng.rx_mem[1][15], u_core.g_eng[2].u_eng.rx_mem[2][15] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +648] -> [u_core.g_eng[2].u_eng.rx_mem[0][1], u_core.g_eng[2].u_eng.rx_mem[1][1], u_core.g_eng[2].u_eng.rx_mem[2][1] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +600] -> [u_core.g_eng[1].u_eng.rx_mem[0][10], u_core.g_eng[1].u_eng.rx_mem[1][10], u_core.g_eng[1].u_eng.rx_mem[2][10] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +652] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[1][10], u_core.g_eng[2].u_eng.rx_mem[2][10] +1] (1 pins)

**max slew**

- new (38):
  - `h_data[14]` (16 pins)
  - `h_data[12]` (8 pins)
  - `h_data[11]` (8 pins)
  - `h_data[3]` (8 pins)
  - `h_data[7]` (5 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[9][0], u_core.g_eng[0].u_eng.cfg[9][1], u_core.g_eng[0].u_eng.cfg[9][2] +63] (5 pins)
  - `h_data[4]` (4 pins)
  - `rst_n` (4 pins)
  - `h_data[6]` (4 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +589] -> [u_core.e_oe_own[17], u_core.e_oe_val[17], u_core.e_out_own[17] +2] (3 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +640] -> [-] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][2], u_core.g_eng[2].u_eng.rx_mem[1][2], u_core.g_eng[2].u_eng.rx_mem[2][2] +1] (3 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +413] -> [u_core.dbg_flat[104], u_core.dbg_flat[105], u_core.dbg_flat[106] +64] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +396] -> [u_core.dbg_flat[53], u_core.dbg_flat[54], u_core.dbg_flat[55] +53] (3 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +107] (3 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.conf_q[0], u_core.conf_q[10], u_core.conf_q[11] +95] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +628] -> [-] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[101], u_core.dbg_flat[102], u_core.dbg_flat[103] +67] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +462] -> [u_core.err[14]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +622] -> [-] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +620] -> [u_core.g_eng[2].u_eng.rx_mem[0][3], u_core.g_eng[2].u_eng.rx_mem[1][3], u_core.g_eng[2].u_eng.rx_mem[2][3] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +641] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[1][0], u_core.g_eng[2].u_eng.rx_mem[2][0] +1] (2 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +7] -> [u_spi.rd_latch[5]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +611] -> [u_core.e_oe_own[36], u_core.e_oe_val[36], u_core.e_out_own[36] +2] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +642] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +617] -> [u_core.e_out_own[29], u_core.e_out_val[29], u_core.err[13]] (2 pins) **touches new-only flops**
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +618] -> [u_core.e_oe_own[39], u_core.e_oe_val[39], u_core.e_out_own[39] +2] (2 pins) **touches new-only flops**
  - logic [h_addr[0], h_addr[1], h_addr[2] +15] -> [u_spi.rd_latch[15]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +13] -> [-] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +491] -> [u_core.g_eng[2].u_eng.rx_mem[0][0], u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[0][11] +61] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[336], u_core.e_oe_val[52], u_core.e_oe_val[53] +21] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +525] -> [u_core.dbg_flat[82]] (2 pins)
  - logic [h_eng[0], h_eng[1], u_core.dbg_flat[212] +62] -> [u_spi.rd_latch[0]] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +18] -> [u_spi.rd_latch[12]] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +414] -> [u_core.dbg_flat[60], u_core.e_out_own[7], u_core.e_out_val[7] +5] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[0][0], u_core.g_eng[0].u_eng.cfg[0][10], u_core.g_eng[0].u_eng.cfg[0][11] +98] (2 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.err[0], u_core.err[10], u_core.err[12] +100] (1 pins)
- fixed (8):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][12], u_core.g_eng[2].u_eng.rx_mem[1][12], u_core.g_eng[2].u_eng.rx_mem[2][12] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +648] -> [u_core.g_eng[2].u_eng.rx_mem[0][1], u_core.g_eng[2].u_eng.rx_mem[1][1], u_core.g_eng[2].u_eng.rx_mem[2][1] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][6], u_core.g_eng[2].u_eng.rx_mem[1][6], u_core.g_eng[2].u_eng.rx_mem[2][6] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +627] -> [u_core.g_eng[2].u_eng.rx_mem[0][8], u_core.g_eng[2].u_eng.rx_mem[1][8], u_core.g_eng[2].u_eng.rx_mem[2][8] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +601] -> [u_core.g_eng[1].u_eng.rx_mem[0][11], u_core.g_eng[1].u_eng.rx_mem[1][11], u_core.g_eng[1].u_eng.rx_mem[2][11] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +635] -> [u_core.g_eng[2].u_eng.rx_mem[0][15], u_core.g_eng[2].u_eng.rx_mem[1][15], u_core.g_eng[2].u_eng.rx_mem[2][15] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +636] -> [u_core.g_eng[2].u_eng.rx_mem[0][10], u_core.g_eng[2].u_eng.rx_mem[1][10], u_core.g_eng[2].u_eng.rx_mem[2][10] +1] (3 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +600] -> [u_core.g_eng[1].u_eng.rx_mem[0][10], u_core.g_eng[1].u_eng.rx_mem[1][10], u_core.g_eng[1].u_eng.rx_mem[2][10] +1] (3 pins)

**max fanout**

- unchanged (15):
  - `h_data[6]` (4 pins)
  - `h_data[14]` (3 pins)
  - `h_data[0]` (3 pins)
  - `h_data[12]` (2 pins)
  - `h_data[4]` (2 pins)
  - `h_data[3]` (2 pins)
  - `h_data[10]` (2 pins)
  - `h_data[8]` (1 pins)
  - `h_data[1]` (1 pins)
  - `h_data[11]` (1 pins)
  - `h_data[7]` (1 pins)
  - `h_data[13]` (1 pins)
  - `h_data[2]` (1 pins)
  - `h_data[9]` (1 pins)
  - `rst_n` (1 pins)
- new (15):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +337] (2 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[131], u_core.dbg_flat[133], u_core.dbg_flat[134] +246] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +314] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +61] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[11]` (1 pins)
  - `h_eng[0]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +72] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +200] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +11] -> [u_core.g_eng[0].u_eng.cfg[3][0], u_core.g_eng[0].u_eng.cfg[3][10], u_core.g_eng[0].u_eng.cfg[3][11] +13] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[8][0], u_core.g_eng[0].u_eng.cfg[8][10], u_core.g_eng[0].u_eng.cfg[8][11] +96] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[20][0], u_core.g_eng[0].u_eng.imem[20][10], u_core.g_eng[0].u_eng.imem[20][11] +61] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[5]` (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[7]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +234] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (1 pins)
  - `u_core.g_eng[0].u_eng.pins_in[18]` (1 pins)
- fixed (16):
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +207] (3 pins)
  - logic [u_core.g_eng[2].u_eng.tx_mem[0][4], u_core.g_eng[2].u_eng.tx_mem[1][4], u_core.g_eng[2].u_eng.tx_mem[2][4] +1] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +152] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +322] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.cfg[7][0], u_core.g_eng[0].u_eng.cfg[7][10], u_core.g_eng[0].u_eng.cfg[7][11] +105] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.flags[0], u_core.flags[1], u_core.flags[2] +111] (1 pins)
  - `u_core.dbg_flat[60]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +489] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +294] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +6] -> [u_core.dbg_flat[256], u_core.dbg_flat[257], u_core.dbg_flat[258] +323] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +72] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +321] (1 pins)
  - `u_core.dbg_flat[150]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +39] -> [u_core.dbg_flat[0], u_core.dbg_flat[100], u_core.dbg_flat[101] +323] (1 pins)
  - `u_core.dbg_flat[12]` (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[128], u_core.dbg_flat[129], u_core.dbg_flat[130] +270] (1 pins)
  - logic [h_cmd[0], h_cmd[1], h_cmd[2] +4] -> [u_core.dbg_flat[181], u_core.dbg_flat[182], u_core.dbg_flat[183] +144] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[17][0], u_core.g_eng[0].u_eng.imem[17][10], u_core.g_eng[0].u_eng.imem[17][11] +60] (1 pins)
  - logic [h_addr[0], h_addr[1], h_addr[2] +1] -> [u_core.g_eng[0].u_eng.imem[18][0], u_core.g_eng[0].u_eng.imem[18][10], u_core.g_eng[0].u_eng.imem[18][11] +60] (1 pins)
