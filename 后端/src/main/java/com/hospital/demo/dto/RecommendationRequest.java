package com.hospital.demo.dto;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.time.LocalDate;

public record RecommendationRequest(
        @NotBlank String patientId,
        @NotBlank String departmentId,
        @NotNull LocalDate visitDate,
        @NotBlank String preferredPeriod,
        @Min(1) @Max(5) int symptomLevel
) {
}
