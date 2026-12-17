/* Included by main.c after the existing motor/protection declarations.
 * USB ISR only fills a mailbox; all motor changes run in the main loop. */
static volatile uint32_t remote_id;
static volatile uint8_t remote_op, remote_value;
static uint32_t remote_ack_id;
static volatile uint32_t remote_last_seen;
static volatile uint8_t remote_ack_pending;
static uint8_t remote_ack_ok, remote_owned;
static uint8_t remote_pwm = 100;
static uint16_t motor_output_duty;

void Motor_Remote_Heartbeat(void) { remote_last_seen = HAL_GetTick(); }

void Motor_Remote_Queue(uint32_t id, uint8_t op, uint8_t value) {
  /* STOP can replace a queued operation or an unsent ACK. */
  if (id && ((!remote_op && !remote_ack_pending) || op == 2)) {
    remote_id = id;
    remote_value = value;
    remote_op = op;
  }
}

static void Motor_Remote_Stop(void) {
  motor_state = 0;
  remote_owned = 0;
  motor_output_duty = 0;
  /* Cancel pending retries without clearing any protection fault. */
  if (stall_state != STALL_STATE_NORMAL) stall_state = STALL_STATE_LOCKED;
  Motor_Stop();
}

static void Motor_Remote_Poll(void) {
  if (remote_owned && (uint32_t)(HAL_GetTick() - remote_last_seen) > 3500)
    Motor_Remote_Stop();
  uint32_t mask = __get_PRIMASK();
  __disable_irq();
  uint8_t op = remote_op, value = remote_value;
  uint32_t id = remote_id;
  remote_op = 0;
  __set_PRIMASK(mask);
  if (op) {
    uint8_t ok = 0;
    if (op == 2) {
      Motor_Remote_Stop();
      ok = 1;
    } else if (!critical_flag && current_fault == FAULT_NONE &&
               stall_state == STALL_STATE_NORMAL && !ai_alarm_flag && ina219_ok) {
      if (op == 1 && remote_pwm && motor_dir == 1 && !motor_state &&
          (uint32_t)(HAL_GetTick() - remote_last_seen) <= 3500) {
        motor_start_tick = HAL_GetTick();
        stall_timer_start = 0;
        motor_state = 1;
        remote_owned = 1;
        ok = 1;
      } else if (op == 3 && (value == 0 || value == 75 || value == 100)) {
        remote_pwm = value;
        if (!value) Motor_Remote_Stop();
        ok = 1;
      }
    }
    remote_ack_id = id;
    remote_ack_ok = ok;
    remote_ack_pending = 1;
  }
  if (remote_ack_pending) {
    char ack[56];
    int len = snprintf(ack, sizeof(ack), "@ACK id=%lu ok=%u\r\n",
                       (unsigned long)remote_ack_id, remote_ack_ok);
    if (len > 0 && len < (int)sizeof(ack) &&
        CDC_Transmit_FS((uint8_t *)ack, (uint16_t)len) == USBD_OK)
      remote_ack_pending = 0;
  }
}
