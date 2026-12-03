---
trigger: always_on
description: Project-specific safety and architecture invariants for the STM32 motor monitoring system.
---

# Project Safety Invariants

- Do not change MCU, DRV8871, INA219, motor or GPIO/timer/I2C mapping without project-wide audit.
- Do not claim encoder PPR/gear ratio/CPR is correct until verified.
- Do not claim INA219 accuracy from theoretical resolution alone.
- Do not use sensor communication failure as a valid zero measurement.
- Do not change thresholds without stating their evidence level.
- Do not add ML/ESP32/RS485/Modbus to the current firmware stabilization phase.
