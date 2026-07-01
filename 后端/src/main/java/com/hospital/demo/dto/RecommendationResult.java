package com.hospital.demo.dto;

import com.hospital.demo.domain.RecommendedSlot;

import java.util.List;

public record RecommendationResult(
        String patientId,
        String departmentId,
        String strategy,
        List<RecommendedSlot> slots
) {
}
