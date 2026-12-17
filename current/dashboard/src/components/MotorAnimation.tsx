interface Props { running: boolean | null; reverse: boolean }

/** Schematic rotor animation; display speed is intentionally not measured RPM. */
export function MotorAnimation({ running, reverse }: Props) {
  return <figure className="motor-animation" data-running={running === true} data-direction={reverse ? "ccw" : "cw"}>
    <svg viewBox="0 0 320 220" role="img" aria-label={`Minh họa động cơ · ${running == null ? "chưa xác nhận trạng thái" : running ? "trục đang quay" : "trục đứng yên"}`}>
      <g stroke="var(--motor-line)" strokeWidth="2" strokeLinejoin="round">
        <path d="M70 162L59 191H99L113 163M211 163L222 191H263L250 161" fill="var(--motor-bottom)" />
        <path d="M69 32H202V169H69C22 169 22 32 69 32Z" fill="var(--motor-front)" />
        <path d="M61 43V157M75 39V162M90 37V164M105 37V164M120 37V164" opacity=".55" />
        <path d="M132 34V167M147 34V167" strokeWidth="5" />
        <rect x="79" y="12" width="58" height="21" rx="5" fill="var(--motor-top)" />
        <path d="M88 21H127" />
        <circle cx="202" cy="100" r="74" fill="var(--motor-bottom)" />
        <circle cx="202" cy="100" r="63" fill="var(--panel-soft)" />
        {[45, 135, 225, 315].map((angle) => <circle key={angle} cx="202" cy="32" r="3" fill="var(--motor-line)" stroke="none" transform={`rotate(${angle} 202 100)`} />)}
      </g>
      <g className="motor-animation-rotor" style={{ animationDirection: reverse ? "reverse" : "normal" }}>
        <circle cx="202" cy="100" r="53" fill="var(--motor-front)" stroke="var(--motor-line)" strokeWidth="2" />
        {[0, 90, 180, 270].map((angle) => <path key={angle} d="M194 82L187 52Q202 45 217 52L210 82Z" fill="var(--accent)" transform={`rotate(${angle} 202 100)`} />)}
        <circle cx="202" cy="50" r="5" fill="var(--signal-current)" stroke="var(--panel-soft)" strokeWidth="2" />
        <circle cx="202" cy="100" r="22" fill="var(--motor-top)" stroke="var(--motor-line)" strokeWidth="2" />
        <path d="M195 88H210V111H195Z" fill="var(--panel-soft)" />
      </g>
      <path d="M164 200H241" stroke="var(--border-strong)" strokeWidth="3" strokeLinecap="round" />
    </svg>
    <figcaption><span className="motor-animation-dot" />{running == null ? "Chưa xác nhận chuyển động" : running ? `Đang quay · ${reverse ? "nghịch" : "thuận"}` : "Đã dừng · theo trạng thái STM32"}<small>Chuyển động minh họa, không theo tỷ lệ RPM</small></figcaption>
  </figure>;
}
