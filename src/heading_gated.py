"""Heading-gated 25°: one gated 25-degree retry within a Forest-Pledge recovery sequence."""

from forest_pledge import ForestPledgeAgent


class HeadingGatedRule(ForestPledgeAgent):
    """Forest-Pledge with one heading-gated 25-degree short-progress retry."""

    TARGET_ANGLE = 90
    SHORT_PROGRESS_CYCLES = 12
    DEFAULT_ANGLE = 30
    RETRY_ANGLE = 25
    RETRY_HEADING_LIMIT = 30
    RESET_HEADING_LIMIT = 5
    DIRECTION = "clockwise"

    def __init__(self, sim):
        super().__init__(sim)
        self.forward_cycles_since_recovery = 0
        self.recovery_sequence_active = False
        self.used_25_in_sequence = False
        self.force_30_until_reset = False
        self.selected_recovery_angle = self.DEFAULT_ANGLE
        self.angle_decisions = []
        self.stable_reset_count = 0

    @classmethod
    def heading_error(cls, angle):
        """Smallest absolute angular distance from the target heading."""
        return abs((angle - cls.TARGET_ANGLE + 180) % 360 - 180)

    def _reset_after_stable_progress(self):
        error = self.heading_error(self.sim.robot_angle)
        if (
            self.recovery_sequence_active
            and self.forward_cycles_since_recovery >= self.SHORT_PROGRESS_CYCLES
            and error <= self.RESET_HEADING_LIMIT
        ):
            self.recovery_sequence_active = False
            self.used_25_in_sequence = False
            self.force_30_until_reset = False
            self.stable_reset_count += 1
            return True
        return False

    def _select_angle(self, progress, heading_error):
        used_before = self.used_25_in_sequence
        forced_before = self.force_30_until_reset

        if not self.recovery_sequence_active:
            self.recovery_sequence_active = True
            return self.DEFAULT_ANGLE, "first_blockage", used_before, forced_before

        short_progress = progress < self.SHORT_PROGRESS_CYCLES
        retry_allowed = (
            short_progress
            and heading_error <= self.RETRY_HEADING_LIMIT
            and not self.used_25_in_sequence
            and not self.force_30_until_reset
        )
        if retry_allowed:
            self.used_25_in_sequence = True
            return self.RETRY_ANGLE, "one_gated_25_retry", used_before, forced_before

        if short_progress and self.used_25_in_sequence:
            self.force_30_until_reset = True
            reason = "short_block_after_25"
        elif self.force_30_until_reset:
            reason = "25_disabled_until_stable_reset"
        elif not short_progress:
            reason = "at_least_12_cycles_without_aligned_reset"
        else:
            reason = "outside_30_degree_retry_gate"
        return self.DEFAULT_ANGLE, reason, used_before, forced_before

    def ForestPledge(self):
        self._reset_after_stable_progress()
        collision_detected = self.sim.collision_check()

        if 90 - self.tolerance <= self.sim.robot_angle <= 90 + self.tolerance:
            self.sim.angle_counter = 0

        if self.state == 0:
            drove_forward = False
            if not self.sim.waypoint_flag:
                self.sim.move_forward()
                drove_forward = True
                if self.sim.distance_traveled >= self.step_size:
                    if self.sim.angle_counter < self.tolerance:
                        self.sim.waypoint_flag = True
                    else:
                        self.sim.recovery_left()
                        self.sim.move_forward()
            else:
                if 90 + self.tolerance < self.sim.robot_angle < 270:
                    self.sim.rotate_right(wp_flag=True)
                elif self.sim.robot_angle < 90 - self.tolerance or self.sim.robot_angle >= 270:
                    self.sim.rotate_left(wp_flag=True)
                else:
                    self.sim.move_forward()
                    drove_forward = True

            if collision_detected[0] == "None" and drove_forward:
                self.forward_cycles_since_recovery += 1
                self._reset_after_stable_progress()

            if collision_detected[0] != "None":
                progress = self.forward_cycles_since_recovery
                error = self.heading_error(self.sim.robot_angle)
                (
                    self.selected_recovery_angle,
                    reason,
                    used_before,
                    forced_before,
                ) = self._select_angle(progress, error)
                self.angle_decisions.append(
                    {
                        "blocked_side": collision_detected[0],
                        "forward_cycles": progress,
                        "heading_error_degrees": error,
                        "used_25_before": used_before,
                        "force_30_before": forced_before,
                        "selected_angle": self.selected_recovery_angle,
                        "selected_direction": self.DIRECTION,
                        "reason": reason,
                        "stable_reset_count": self.stable_reset_count,
                    }
                )
                self.state = 1
                self.sim.waypoint_flag = False
                self.sim.distance_traveled = 0
                self.forward_cycles_since_recovery = 0

        elif self.state == 1:
            self.sim.move_backward()
            fixed_angle = self.sim.turning_degree
            self.sim.turning_degree = self.selected_recovery_angle
            try:
                self.sim.rotate_right()
            finally:
                self.sim.turning_degree = fixed_angle

            if collision_detected[0] == "None":
                self.state = 0
