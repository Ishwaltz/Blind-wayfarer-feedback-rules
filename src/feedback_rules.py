"""Six feedback rules; common Forest-Pledge cycle logic is retained exactly.

The collision reading precedes the drive/reverse command. This ordering is
intentional, including when that reading controls the subsequent state change.
"""
from forest_pledge import ForestPledgeAgent


class FeedbackRule(ForestPledgeAgent):
    """Shared implementation for five short-progress rules."""
    SHORT_PROGRESS_CYCLES = 12

    def __init__(self, sim, rule):
        super().__init__(sim)
        self.rule = rule
        self.forward_cycles_since_recovery = 0
        self.has_completed_recovery = False
        self.consecutive_short_failures = 0
        self.selected_recovery_angle = 30
        self.selected_recovery_direction = 'clockwise'
        self.angle_decisions = []

    def _select_recovery(self):
        if not self.has_completed_recovery:
            self.consecutive_short_failures = 0
        elif self.forward_cycles_since_recovery < self.SHORT_PROGRESS_CYCLES:
            self.consecutive_short_failures += 1
            if self.rule == 'cyclic_30_10_10' and self.consecutive_short_failures > 2:
                self.consecutive_short_failures = 0
        else:
            self.consecutive_short_failures = 0
        count = self.consecutive_short_failures
        if count == 0:
            return 30, 'clockwise'
        if self.rule in ('clockwise_10_50', 'counterclockwise_10_50'):
            direction = 'counterclockwise' if self.rule.startswith('counter') else 'clockwise'
            return (10 if count == 1 else 50), direction
        return (25 if self.rule == 'repeated_25' else 10), 'clockwise'

    def ForestPledge(self):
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
            if collision_detected[0] == 'None' and drove_forward:
                self.forward_cycles_since_recovery += 1
            if collision_detected[0] != 'None':
                progress = self.forward_cycles_since_recovery
                self.selected_recovery_angle, self.selected_recovery_direction = self._select_recovery()
                self.angle_decisions.append(dict(blocked_side=collision_detected[0], forward_cycles=progress,
                    short_failure_count=self.consecutive_short_failures, selected_angle=self.selected_recovery_angle,
                    selected_direction=self.selected_recovery_direction))
                self.state = 1
                self.sim.waypoint_flag = False
                self.sim.distance_traveled = 0
                self.forward_cycles_since_recovery = 0
        elif self.state == 1:
            self.sim.move_backward()
            fixed_angle = self.sim.turning_degree
            self.sim.turning_degree = self.selected_recovery_angle
            try:
                if self.selected_recovery_direction == 'clockwise':
                    self.sim.rotate_right()
                else:
                    self.sim.rotate_left()
            finally:
                self.sim.turning_degree = fixed_angle
            if collision_detected[0] == 'None':
                self.state = 0
                self.has_completed_recovery = True
