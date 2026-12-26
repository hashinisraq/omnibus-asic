# RTL waveforms in GTKWave

Screenshots of GTKWave showing the **RTL** (`pe_core` with its engines, simulated by Icarus
Verilog) during the lockstep tests: every test below passed while it was recorded, with the RTL
compared against the golden model every clock. Each picture shows the pins the test toggles,
named after the protocol signal (open-drain `uio` lines show the chip's drive enable and the
line level), plus the host command bus `h_cmd` and `rst_n`. Zoomed to the whole test. The top scope of each dump is labelled `omnibus` (the simulated top module is `pe_core`). The pictures were recorded on a local Ubuntu install under WSL2 with `tools/gtkwave_shots.py` (Icarus, cocotb, GTKWave on Xvfb).

Reproduce (needs Icarus, cocotb, GTKWave; Xvfb and ImageMagick only for the automatic shots):

```
python3 tools/gtkwave_shots.py                 # all tests, screenshots into docs/images/gtkwave/
python3 tools/gtkwave_shots.py test_uart_tx    # one test
python3 tools/gtkwave_shots.py --no-shots      # only the dumps, then open one yourself:
cd build/gtkwave && gtkwave test_uart_tx.gtkw
```

The clock-by-clock pictures of every protocol from the golden model are in
[waveforms.md](waveforms.md).

## UART TX 8N1

Test `test_uart_tx` (`verif/test_core.py`).

![UART TX 8N1](images/gtkwave/test_uart_tx.png)

## UART RX 8N1

Test `test_uart_rx` (`verif/test_core.py`).

![UART RX 8N1](images/gtkwave/test_uart_rx.png)

## UART 8E1 / 8O1 and RS-485 driver enable

Test `test_uart_parity_and_rs485` (`verif/test_core.py`).

![UART 8E1 / 8O1 and RS-485 driver enable](images/gtkwave/test_uart_parity_and_rs485.png)

## SPI controller mode 0, loopback

Test `test_spi_mode0_loopback` (`verif/test_core.py`).

![SPI controller mode 0, loopback](images/gtkwave/test_spi_mode0_loopback.png)

## SPI controller modes 0-3 with CS

Test `test_spi_modes_with_cs` (`verif/test_core.py`).

![SPI controller modes 0-3 with CS](images/gtkwave/test_spi_modes_with_cs.png)

## SPI target

Test `test_spi_target` (`verif/test_core.py`).

![SPI target](images/gtkwave/test_spi_target.png)

## I2C controller

Test `test_i2c_controller` (`verif/test_core.py`).

![I2C controller](images/gtkwave/test_i2c_controller.png)

## SMBus with hardware PEC

Test `test_smbus_pec` (`verif/test_core.py`).

![SMBus with hardware PEC](images/gtkwave/test_smbus_pec.png)

## I2C target

Test `test_i2c_target` (`verif/test_core.py`).

![I2C target](images/gtkwave/test_i2c_target.png)

## JTAG IDCODE read

Test `test_jtag_idcode` (`verif/test_core.py`).

![JTAG IDCODE read](images/gtkwave/test_jtag_idcode.png)

## SWD

Test `test_swd` (`verif/test_core.py`).

![SWD](images/gtkwave/test_swd.png)

## MDIO

Test `test_mdio` (`verif/test_core.py`).

![MDIO](images/gtkwave/test_mdio.png)

## 1-Wire READ ROM

Test `test_onewire_read_rom` (`verif/test_core.py`).

![1-Wire READ ROM](images/gtkwave/test_onewire_read_rom.png)

## PS/2 device to host

Test `test_ps2_rx` (`verif/test_core.py`).

![PS/2 device to host](images/gtkwave/test_ps2_rx.png)

## NEC infrared TX and capture

Test `test_nec_ir_loopback` (`verif/test_core.py`).

![NEC infrared TX and capture](images/gtkwave/test_nec_ir_loopback.png)

## Manchester TX and RX

Test `test_manchester_loopback` (`verif/test_core.py`).

![Manchester TX and RX](images/gtkwave/test_manchester_loopback.png)

## WS2812

Test `test_ws2812` (`verif/test_core.py`).

![WS2812](images/gtkwave/test_ws2812.png)

## USB low speed TX

Test `test_usb_ls_tx` (`verif/test_core.py`).

![USB low speed TX](images/gtkwave/test_usb_ls_tx.png)

## CAN TX, ACK, arbitration, monitor

Test `test_can` (`verif/test_core.py`).

![CAN TX, ACK, arbitration, monitor](images/gtkwave/test_can.png)

## Line coder: USB, HDLC, Manchester

Test `test_linecode_usb_hdlc_manchester` (`verif/test_core.py`).

![Line coder: USB, HDLC, Manchester](images/gtkwave/test_linecode_usb_hdlc_manchester.png)

## Line coder: CAN TX bit stuffing

Test `test_linecode_can_tx_stuff` (`verif/test_core.py`).

![Line coder: CAN TX bit stuffing](images/gtkwave/test_linecode_can_tx_stuff.png)

## Line coder: CAN RX destuffing

Test `test_linecode_can_destuff` (`verif/test_core.py`).

![Line coder: CAN RX destuffing](images/gtkwave/test_linecode_can_destuff.png)

## UART and I2C on two engines at once

Test `test_concurrent_uart_and_i2c` (`verif/test_core.py`).

![UART and I2C on two engines at once](images/gtkwave/test_concurrent_uart_and_i2c.png)

## DMX512, LIN, Modbus, Wiegand, DALI, I2S, quadrature, PWM, DShot, microwire

Test `test_phase3_protocols` (`verif/test_core.py`).

![DMX512, LIN, Modbus, Wiegand, DALI, I2S, quadrature, PWM, DShot, microwire](images/gtkwave/test_phase3_protocols.png)

## Batch C: BMC, I2S RX, UART 9-bit, PS/2 TX, SPI 3-wire, DMX RX, 595/165, Wiegand RX

Test `test_batch_c_protocols` (`verif/test_core.py`).

![Batch C: BMC, I2S RX, UART 9-bit, PS/2 TX, SPI 3-wire, DMX RX, 595/165, Wiegand RX](images/gtkwave/test_batch_c_protocols.png)
