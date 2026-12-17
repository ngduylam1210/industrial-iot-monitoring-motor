"""Reproducible Release verification build; never flashes a board."""
from pathlib import Path
import os
import subprocess

ROOT = Path(__file__).resolve().parents[2]
MOTOR = ROOT / "current/STM32_Project/motor"
OUTPUT = ROOT / "current/dashboard/.verification/web-control/release"


def main():
    configured = os.environ.get("ARM_GCC_BIN")
    binary = (Path(configured) if configured else next(Path("C:/ST").glob(
        "STM32CubeIDE*/STM32CubeIDE/plugins/*gnu-tools*/tools/bin")))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    includes = ["Core/Inc", "Drivers/STM32F1xx_HAL_Driver/Inc",
        "Drivers/STM32F1xx_HAL_Driver/Inc/Legacy", "Drivers/CMSIS/Include",
        "Drivers/CMSIS/Device/ST/STM32F1xx/Include", "USB_DEVICE/App", "USB_DEVICE/Target",
        "Middlewares/ST/STM32_USB_Device_Library/Core/Inc",
        "Middlewares/ST/STM32_USB_Device_Library/Class/CDC/Inc"]
    flags = ["-mcpu=cortex-m3", "-mthumb", "-mfloat-abi=soft", "-Os", "-g0",
             "-ffunction-sections", "-fdata-sections", "-Wall", "-DUSE_HAL_DRIVER", "-DSTM32F103xB"]
    flags += ["-I" + str(MOTOR / folder) for folder in includes]
    sources = []
    for folder in ("Core/Src", "Drivers/STM32F1xx_HAL_Driver/Src", "USB_DEVICE",
                   "Middlewares/ST/STM32_USB_Device_Library"):
        sources.extend(sorted((MOTOR / folder).rglob("*.c")))
    sources.extend(sorted((MOTOR / "Core/Startup").glob("*.s")))
    objects = []
    for index, source in enumerate(sources):
        obj = OUTPUT / f"{index}_{source.stem}.o"
        subprocess.run([str(binary / "arm-none-eabi-gcc.exe"), *flags, "-c", str(source), "-o", str(obj)], check=True)
        objects.append(str(obj))
    elf = OUTPUT / "motor.elf"
    subprocess.run([str(binary / "arm-none-eabi-gcc.exe"), *objects, "-o", str(elf),
        "-mcpu=cortex-m3", "-mthumb", "-mfloat-abi=soft", "-T" + str(MOTOR / "STM32F103C8TX_FLASH.ld"),
        "--specs=nosys.specs", "--specs=nano.specs", "-static", "-Wl,--gc-sections",
        "-u", "_printf_float", "-Wl,--start-group", "-lc", "-lm", "-Wl,--end-group"], check=True)
    subprocess.run([str(binary / "arm-none-eabi-objcopy.exe"), "-O", "ihex", str(elf), str(OUTPUT / "motor.hex")], check=True)
    subprocess.run([str(binary / "arm-none-eabi-size.exe"), str(elf)], check=True)
    print(f"Built {len(sources)} sources. Artifacts: {OUTPUT}. Bench verification required.")


if __name__ == "__main__":
    main()
