import { useState } from "react";
import {
  ArrowDownToLine,
  CircleAlert,
  CircleCheck,
  Clock3,
  List,
  Search,
  ShieldAlert,
} from "lucide-react";
import { useMotorStore } from "../store/motorStore";
import { csvCell, downloadFile, formatTime } from "../lib/utils";
import type { Severity } from "../types/motor";
import { Button } from "./ui/button";
import { Tip } from "./ui/tooltip";

const severityLabels: Record<Severity, string> = {
  info: "Thông tin",
  success: "Thành công",
  warning: "Cảnh báo",
  danger: "Nguy hiểm",
};
const severityIcons = {
  info: Clock3,
  success: CircleCheck,
  warning: CircleAlert,
  danger: ShieldAlert,
};

export function EventLog() {
  const events = useMotorStore((s) => s.events);
  const log = useMotorStore((s) => s.log);
  const [filter, setFilter] = useState<"all" | "alerts">("all");
  const [query, setQuery] = useState("");
  const filtered = events.filter(
    (event) =>
      (filter === "all" ||
        event.severity === "warning" ||
        event.severity === "danger") &&
      event.message
        .toLocaleLowerCase("vi")
        .includes(query.toLocaleLowerCase("vi")),
  );
  const [limit, setLimit] = useState(6);
  const alerts = events.filter(
    (e) => e.severity === "danger" || e.severity === "warning",
  ).length;
  const exportEvents = () => {
    const rows = [
      "thoi_gian,muc_do,nguon,noi_dung",
      ...events.map((event) =>
        [
          new Date(event.timestamp).toISOString(),
          severityLabels[event.severity],
          event.source === "system"
            ? "Hệ thống"
            : event.source === "control"
              ? "Điều khiển"
              : "Cảm biến",
          event.message,
        ]
          .map(csvCell)
          .join(","),
      ),
    ];
    downloadFile(rows.join("\r\n"), `motor-nhat-ky-${Date.now()}.csv`);
    log("Xuất nhật ký sự kiện thành CSV.", "info", "control");
  };
  return (
    <section
      id="logs"
      className="panel event-panel"
      aria-labelledby="event-title"
    >
      <div className="panel-heading">
        <div>
          <span className="eyebrow">LỊCH SỬ VẬN HÀNH</span>
          <h2 id="event-title">
            Nhật ký sự kiện <span className="count-badge">{events.length}</span>
          </h2>
        </div>
        <div className="event-actions">
          <label className="search-field">
            <Search size={14} />
            <input
              aria-label="Tìm trong nhật ký"
              placeholder="Tìm sự kiện…"
              value={query}
              onChange={(event) => {
                setQuery(event.target.value);
                setLimit(6);
              }}
            />
          </label>
          <Tip label="Tải toàn bộ nhật ký hiện có dưới dạng CSV.">
            <Button
              variant="outline"
              size="sm"
              onClick={exportEvents}
              disabled={!events.length}
            >
              <ArrowDownToLine size={14} />
              <span>Xuất nhật ký</span>
            </Button>
          </Tip>
        </div>
      </div>
      <div className="event-filter">
        <div className="filter-pills">
          <button
            className={filter === "all" ? "selected" : ""}
            aria-pressed={filter === "all"}
            onClick={() => {
              setFilter("all");
              setLimit(6);
              log("Lọc nhật ký: tất cả sự kiện.", "info", "control");
            }}
          >
            Tất cả sự kiện
          </button>
          <button
            className={filter === "alerts" ? "selected" : ""}
            aria-pressed={filter === "alerts"}
            onClick={() => {
              setFilter("alerts");
              setLimit(6);
              log("Lọc nhật ký: cảnh báo.", "info", "control");
            }}
          >
            Cảnh báo <span>{alerts}</span>
          </button>
        </div>
        <span className="muted log-limit">Lưu tối đa 500 sự kiện / phiên</span>
      </div>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th>THỜI GIAN</th>
              <th>MỨC ĐỘ</th>
              <th>NỘI DUNG SỰ KIỆN</th>
              <th>NGUỒN</th>
            </tr>
          </thead>
          <tbody>
            {filtered.slice(0, limit).map((event) => {
              const Icon = severityIcons[event.severity];
              return (
                <tr key={event.id}>
                  <td className="event-time">
                    {formatTime(event.timestamp)}
                    <span>
                      {new Date(event.timestamp).toLocaleDateString("vi-VN")}
                    </span>
                  </td>
                  <td>
                    <span className={`event-severity ${event.severity}`}>
                      <Icon size={13} />
                      {severityLabels[event.severity]}
                    </span>
                  </td>
                  <td className="event-message">{event.message}</td>
                  <td>
                    <span className="event-source">
                      {event.source === "system"
                        ? "Hệ thống"
                        : event.source === "control"
                          ? "Điều khiển"
                          : "Cảm biến"}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {!filtered.length && (
          <div className="empty-log">
            <List size={25} />
            <p>
              {query
                ? "Không tìm thấy sự kiện phù hợp."
                : filter === "alerts"
                  ? "Chưa có cảnh báo trong phiên này."
                  : "Sự kiện sẽ xuất hiện khi bạn thao tác với thiết bị."}
            </p>
          </div>
        )}
      </div>
      <div className="event-footer">
        <span>
          Hiển thị {Math.min(limit, filtered.length)} / {filtered.length} sự
          kiện
        </span>
        <Button
          variant="ghost"
          size="sm"
          disabled={limit >= filtered.length}
          onClick={() => {
            setLimit((v) => v + 10);
            log("Xem thêm sự kiện trong nhật ký.", "info", "control");
          }}
        >
          Xem thêm <span aria-hidden="true">↗</span>
        </Button>
      </div>
    </section>
  );
}
