import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { SensorReading, Thresholds } from "../types/motor";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
export function formatNumber(value: number, digits = 1) {
  return new Intl.NumberFormat("vi-VN", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}
export function formatTime(timestamp: number, seconds = true) {
  return new Date(timestamp).toLocaleTimeString("vi-VN", {
    hour: "2-digit",
    minute: "2-digit",
    ...(seconds ? { second: "2-digit" } : {}),
  });
}
export function formatDuration(milliseconds: number) {
  const total = Math.max(0, Math.floor(milliseconds / 1000));
  return `${String(Math.floor(total / 3600)).padStart(2, "0")}:${String(Math.floor(total / 60) % 60).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}
export function readingSeverity(
  reading: SensorReading | null,
  thresholds: Thresholds,
) {
  if (!reading) return "normal";
  if (
    reading.voltage === null ||
    reading.current === null ||
    reading.power === null ||
    reading.rpm === null
  )
    return "danger";
  if (
    reading.current >= thresholds.dangerCurrent ||
    (reading.temperature ?? 0) >= thresholds.dangerTemperature
  )
    return "danger";
  if (
    reading.current >= thresholds.warningCurrent ||
    (reading.temperature ?? 0) >= thresholds.warningTemperature
  )
    return "warning";
  return "normal";
}
export function downloadFile(
  content: string,
  filename: string,
  type = "text/csv;charset=utf-8",
) {
  const url = URL.createObjectURL(new Blob(["\uFEFF", content], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function csvCell(value: string | number) {
  // Ngăn ô nhật ký bị trình đọc bảng tính diễn giải thành công thức.
  const text = String(value).replace(/^[=+\-@]/, "'$&");
  return `"${text.replaceAll('"', '""')}"`;
}
