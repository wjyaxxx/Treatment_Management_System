package com.hospital.demo.domain;

import java.util.List;

public record RecommendedSlot(
        String slotId,
        String doctorId,
        String doctorName,
        String roomName,
        String timeSlot,
        int estimatedWaitingMinutes,
        int remaining,
        double score,
        List<String> reasons
) {
}
