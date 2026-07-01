package com.hospital.demo.domain;

public record ReservationResult(boolean success, String message, int remaining, String reservationId) {
}
