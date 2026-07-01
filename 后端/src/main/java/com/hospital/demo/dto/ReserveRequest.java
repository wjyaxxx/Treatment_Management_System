package com.hospital.demo.dto;

import jakarta.validation.constraints.NotBlank;

public record ReserveRequest(
        @NotBlank String slotId,
        @NotBlank String patientId,
        @NotBlank String doctorId
) {
}
