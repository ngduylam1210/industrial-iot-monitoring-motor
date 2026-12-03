# Priority Queue

## P0 — stop everything else for actionable issues

1. Wrong timer/PWM frequency or unsafe motor control
2. Encoder configuration/PPR/CPR uncertainty affecting RPM truth
3. INA219 configuration/calibration/unit errors
4. Sensor-failure logic that masquerades as zero data
5. Protection path that can fail to put the motor in a safe state

## P1 — core product function

- Validated RPM
- Validated V/I/P
- Protection thresholds based on measured evidence
- Structured data record and logging

## P2 — architecture/performance

- FreeRTOS migration
- Ring buffer/queue where justified
- lightweight filtering after raw-data baseline exists
- PC data pipeline and ML

## P3 — cleanup

- naming cleanup
- comments
- cosmetic LCD improvements
- nonessential refactoring

## WIP rule

Solo developer + AI: maximum 2 implementation tasks IN_PROGRESS at once, and maximum 1 hardware-risk task at once.
