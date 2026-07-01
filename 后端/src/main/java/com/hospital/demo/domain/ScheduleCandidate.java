package com.hospital.demo.domain;

public record ScheduleCandidate(
        String slotId,
        String doctorId,
        String doctorName,
        String roomName,
        String timeSlot,
        int estimatedWaitingMinutes,
        int remaining,
        double doctorLoad,
        double peakIndex,
        double satisfactionRate
) {
}
