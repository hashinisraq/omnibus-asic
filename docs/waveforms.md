# Protocol waveforms

One picture per supported protocol, recorded clock by clock from the golden model in the
test that verifies it (the model the RTL is checked against every clock). Green: inputs
(`ui`), blue: outputs (`uo`), purple: bidirectional (`uio`; while the chip does not drive
a line it shows the level the device model puts there, so open-drain buses show the bus).
Only pins that change are drawn. Regenerate with `python3 tools/render_waves.py`.

- [UART TX 8N1](#uart-tx-8n1)
- [UART RX 8N1](#uart-rx-8n1)
- [UART 8E1 / 8O1 TX + RX](#uart-8e1--8o1-tx--rx)
- [UART + RS-485 driver enable](#uart--rs-485-driver-enable)
- [SPI controller mode 0, streaming](#spi-controller-mode-0-streaming)
- [SPI controller mode 0 + CS](#spi-controller-mode-0--cs)
- [SPI controller mode 1 + CS](#spi-controller-mode-1--cs)
- [SPI controller mode 2 + CS](#spi-controller-mode-2--cs)
- [SPI controller mode 3 + CS](#spi-controller-mode-3--cs)
- [SPI target](#spi-target)
- [SPI 3-wire, half duplex, with CS](#spi-3-wire-half-duplex-with-cs)
- [I2C controller (write, then read with repeated START)](#i2c-controller-write-then-read-with-repeated-start)
- [SMBus with hardware PEC](#smbus-with-hardware-pec)
- [I2C target](#i2c-target)
- [SWD (ARM debug)](#swd-arm-debug)
- [MDIO (Ethernet PHY)](#mdio-ethernet-phy)
- [JTAG (IDCODE read)](#jtag-idcode-read)
- [1-Wire (reset, presence, READ ROM)](#1-wire-reset-presence-read-rom)
- [PS/2 device to host](#ps2-device-to-host)
- [PS/2 host to device](#ps2-host-to-device)
- [NEC infrared TX + pulse capture RX](#nec-infrared-tx--pulse-capture-rx)
- [RC-5 infrared](#rc-5-infrared)
- [Manchester TX + RX](#manchester-tx--rx)
- [Manchester TX by the line coder (f_clk / 2)](#manchester-tx-by-the-line-coder-f_clk--2)
- [WS2812 / NeoPixel](#ws2812--neopixel)
- [USB low speed TX](#usb-low-speed-tx)
- [USB low speed TX (line coder) + RX](#usb-low-speed-tx-line-coder--rx)
- [CAN 2.0 TX with ACK + bus monitor](#can-20-tx-with-ack--bus-monitor)
- [CAN monitor with hardware destuffing](#can-monitor-with-hardware-destuffing)
- [HDLC / SDLC TX + RX](#hdlc--sdlc-tx--rx)
- [DMX512-A TX](#dmx512-a-tx)
- [DMX512-A RX](#dmx512-a-rx)
- [LIN 2.x master](#lin-2x-master)
- [MIDI (UART at 31,250 baud)](#midi-uart-at-31250-baud)
- [Modbus RTU (CRC-16 by the engine)](#modbus-rtu-crc-16-by-the-engine)
- [Wiegand 26 TX](#wiegand-26-tx)
- [Wiegand RX (timestamped bits)](#wiegand-rx-timestamped-bits)
- [DALI forward frame](#dali-forward-frame)
- [I2S stereo TX](#i2s-stereo-tx)
- [I2S RX (loopback from I2S TX)](#i2s-rx-loopback-from-i2s-tx)
- [Quadrature encoder](#quadrature-encoder)
- [PWM / servo](#pwm--servo)
- [DShot600](#dshot600)
- [Microwire (93C46 EEPROM)](#microwire-93c46-eeprom)
- [Biphase-mark code TX + RX](#biphase-mark-code-tx--rx)
- [UART 9-bit multidrop TX + RX](#uart-9-bit-multidrop-tx--rx)
- [GPIO expander: 74HC595 + 74HC165 chains](#gpio-expander-74hc595--74hc165-chains)
- [Logic analyzer (captures a UART frame from another engine)](#logic-analyzer-captures-a-uart-frame-from-another-engine)

## UART TX 8N1

Program: `uart_tx.asm`. Recorded from `test_uart_tx`.

![UART TX 8N1](images/waves/uart_tx_8n1.svg)

## UART RX 8N1

Program: `uart_rx.asm`. Recorded from `test_uart_rx`.

![UART RX 8N1](images/waves/uart_rx_8n1.svg)

## UART 8E1 / 8O1 TX + RX

Program: `uart_tx_parity.asm`, `uart_rx_parity.asm`. Recorded from `test_uart_parity_tx_rx`.

![UART 8E1 / 8O1 TX + RX](images/waves/uart_8e1__8o1_tx__rx.svg)

## UART + RS-485 driver enable

Program: `uart_tx_rs485.asm`. Recorded from `test_uart_rs485_direction`.

![UART + RS-485 driver enable](images/waves/uart__rs_485_driver_enable.svg)

## SPI controller mode 0, streaming

Program: `spi_mode0.asm`. Recorded from `test_spi_mode0_loopback`.

![SPI controller mode 0, streaming](images/waves/spi_controller_mode_0_streaming.svg)

## SPI controller mode 0 + CS

Program: `spi_mode0_cs.asm`. Recorded from `test_spi_modes_with_cs`.

![SPI controller mode 0 + CS](images/waves/spi_controller_mode_0__cs.svg)

## SPI controller mode 1 + CS

Program: `spi_mode1_cs.asm`. Recorded from `test_spi_modes_with_cs`.

![SPI controller mode 1 + CS](images/waves/spi_controller_mode_1__cs.svg)

## SPI controller mode 2 + CS

Program: `spi_mode2_cs.asm`. Recorded from `test_spi_modes_with_cs`.

![SPI controller mode 2 + CS](images/waves/spi_controller_mode_2__cs.svg)

## SPI controller mode 3 + CS

Program: `spi_mode3_cs.asm`. Recorded from `test_spi_modes_with_cs`.

![SPI controller mode 3 + CS](images/waves/spi_controller_mode_3__cs.svg)

## SPI target

Program: `spi_target.asm`. Recorded from `test_spi_target`.

![SPI target](images/waves/spi_target.svg)

## SPI 3-wire, half duplex, with CS

Program: `spi_3wire.asm`. Recorded from `test_spi_3wire_write_and_read`.

![SPI 3-wire, half duplex, with CS](images/waves/spi_3_wire_half_duplex_with_cs.svg)

## I2C controller (write, then read with repeated START)

Program: `i2c_controller.asm`. Recorded from `test_i2c_write_then_read`.

![I2C controller (write, then read with repeated START)](images/waves/i2c_controller_write_then_read_with_repeated_start.svg)

## SMBus with hardware PEC

Program: `i2c_controller_pec.asm`. Recorded from `test_smbus_pec`.

![SMBus with hardware PEC](images/waves/smbus_with_hardware_pec.svg)

## I2C target

Program: `i2c_target.asm`. Recorded from `test_i2c_target`.

![I2C target](images/waves/i2c_target.svg)

## SWD (ARM debug)

Program: `bidir_shift.asm`. Recorded from `test_swd`.

![SWD (ARM debug)](images/waves/swd_arm_debug.svg)

## MDIO (Ethernet PHY)

Program: `bidir_shift.asm`. Recorded from `test_mdio`.

![MDIO (Ethernet PHY)](images/waves/mdio_ethernet_phy.svg)

## JTAG (IDCODE read)

Program: `jtag.asm`. Recorded from `test_jtag_idcode`.

![JTAG (IDCODE read)](images/waves/jtag_idcode_read.svg)

## 1-Wire (reset, presence, READ ROM)

Program: `onewire.asm`. Recorded from `test_onewire_read_rom`.

![1-Wire (reset, presence, READ ROM)](images/waves/1_wire_reset_presence_read_rom.svg)

## PS/2 device to host

Program: `ps2_rx.asm`. Recorded from `test_ps2_rx`.

![PS/2 device to host](images/waves/ps_2_device_to_host.svg)

## PS/2 host to device

Program: `ps2_tx.asm`. Recorded from `test_ps2_host_to_device`.

![PS/2 host to device](images/waves/ps_2_host_to_device.svg)

## NEC infrared TX + pulse capture RX

Program: `ir_tx.asm`, `pulse_capture.asm`. Recorded from `test_nec_ir_loopback`.

![NEC infrared TX + pulse capture RX](images/waves/nec_infrared_tx__pulse_capture_rx.svg)

## RC-5 infrared

Program: `ir_tx.asm`, `pulse_capture.asm`. Recorded from `test_rc5_on_ir_tx`.

![RC-5 infrared](images/waves/rc_5_infrared.svg)

## Manchester TX + RX

Program: `manchester_tx.asm`, `manchester_rx.asm`. Recorded from `test_manchester_loopback`.

![Manchester TX + RX](images/waves/manchester_tx__rx.svg)

## Manchester TX by the line coder (f_clk / 2)

Program: `manchester_tx_lc.asm`. Recorded from `test_manchester_lc_tx`.

![Manchester TX by the line coder (f_clk / 2)](images/waves/manchester_tx_by_the_line_coder_f_clk__2.svg)

## WS2812 / NeoPixel

Program: `ws2812.asm`. Recorded from `test_ws2812`.

![WS2812 / NeoPixel](images/waves/ws2812__neopixel.svg)

## USB low speed TX

Program: `usb_ls_tx.asm`. Recorded from `test_usb_ls_tx`.

![USB low speed TX](images/waves/usb_low_speed_tx.svg)

## USB low speed TX (line coder) + RX

Program: `usb_ls_tx_lc.asm`, `usb_ls_rx.asm`. Recorded from `test_usb_lc_tx_and_rx`.

![USB low speed TX (line coder) + RX](images/waves/usb_low_speed_tx_line_coder__rx.svg)

## CAN 2.0 TX with ACK + bus monitor

Program: `can_tx.asm`, `can_rx.asm`. Recorded from `test_can_tx_ack_and_monitor`.

![CAN 2.0 TX with ACK + bus monitor](images/waves/can_2_0_tx_with_ack__bus_monitor.svg)

## CAN monitor with hardware destuffing

Program: `can_rx_lc.asm`. Recorded from `test_can_rx_destuffed`.

![CAN monitor with hardware destuffing](images/waves/can_monitor_with_hardware_destuffing.svg)

## HDLC / SDLC TX + RX

Program: `hdlc_tx.asm`, `hdlc_rx.asm`. Recorded from `test_hdlc_tx_rx`.

![HDLC / SDLC TX + RX](images/waves/hdlc__sdlc_tx__rx.svg)

## DMX512-A TX

Program: `dmx512_tx.asm`. Recorded from `test_dmx512`.

![DMX512-A TX](images/waves/dmx512_a_tx.svg)

## DMX512-A RX

Program: `dmx512_rx.asm`. Recorded from `test_dmx512_rx_reference_wave`.

![DMX512-A RX](images/waves/dmx512_a_rx.svg)

## LIN 2.x master

Program: `lin_master.asm`. Recorded from `test_lin_master`.

![LIN 2.x master](images/waves/lin_2_x_master.svg)

## MIDI (UART at 31,250 baud)

Program: `uart_tx.asm`. Recorded from `test_midi_on_uart_tx`.

![MIDI (UART at 31,250 baud)](images/waves/midi_uart_at_31_250_baud.svg)

## Modbus RTU (CRC-16 by the engine)

Program: `modbus_rtu_tx.asm`. Recorded from `test_modbus_rtu_crc_appended`.

![Modbus RTU (CRC-16 by the engine)](images/waves/modbus_rtu_crc_16_by_the_engine.svg)

## Wiegand 26 TX

Program: `wiegand_tx.asm`. Recorded from `test_wiegand26`.

![Wiegand 26 TX](images/waves/wiegand_26_tx.svg)

## Wiegand RX (timestamped bits)

Program: `wiegand_rx.asm`. Recorded from `test_wiegand_rx_reference_wave`.

![Wiegand RX (timestamped bits)](images/waves/wiegand_rx_timestamped_bits.svg)

## DALI forward frame

Program: `dali_tx.asm`. Recorded from `test_dali_forward_frame`.

![DALI forward frame](images/waves/dali_forward_frame.svg)

## I2S stereo TX

Program: `i2s_tx.asm`. Recorded from `test_i2s_stereo`.

![I2S stereo TX](images/waves/i2s_stereo_tx.svg)

## I2S RX (loopback from I2S TX)

Program: `i2s_tx.asm`, `i2s_rx.asm`. Recorded from `test_i2s_tx_to_rx_loopback`.

![I2S RX (loopback from I2S TX)](images/waves/i2s_rx_loopback_from_i2s_tx.svg)

## Quadrature encoder

Program: `quadrature.asm`. Recorded from `test_quadrature_decoder`.

![Quadrature encoder](images/waves/quadrature_encoder.svg)

## PWM / servo

Program: `pwm.asm`. Recorded from `test_pwm_servo`.

![PWM / servo](images/waves/pwm__servo.svg)

## DShot600

Program: `dshot.asm`. Recorded from `test_dshot600`.

![DShot600](images/waves/dshot600.svg)

## Microwire (93C46 EEPROM)

Program: `microwire.asm`. Recorded from `test_microwire_93c46`.

![Microwire (93C46 EEPROM)](images/waves/microwire_93c46_eeprom.svg)

## Biphase-mark code TX + RX

Program: `bmc_tx.asm`, `bmc_rx.asm`. Recorded from `test_bmc_loopback`.

![Biphase-mark code TX + RX](images/waves/biphase_mark_code_tx__rx.svg)

## UART 9-bit multidrop TX + RX

Program: `uart9_tx.asm`, `uart9_rx.asm`. Recorded from `test_uart9_tx_to_rx_loopback`.

![UART 9-bit multidrop TX + RX](images/waves/uart_9_bit_multidrop_tx__rx.svg)

## GPIO expander: 74HC595 + 74HC165 chains

Program: `shift_io.asm`. Recorded from `test_shift_io_595_165_chains`.

![GPIO expander: 74HC595 + 74HC165 chains](images/waves/gpio_expander_74hc595__74hc165_chains.svg)

## Logic analyzer (captures a UART frame from another engine)

Program: `logic_analyzer.asm`. Recorded from `examples/05_logic_analyzer.py`.

![Logic analyzer (captures a UART frame from another engine)](images/waves/logic_analyzer_captures_a_uart_frame_from_another_engine.svg)

CRC-8/16 streaming (`crc_stream.asm`) has no pin activity: it computes a CRC over FIFO
data inside the engine, so it has no waveform.
