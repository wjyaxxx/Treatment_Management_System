package com.hospital.demo.dto;

public record QueueForecastResult(
        int waitingPatients,
        int availableDoctors,
        int hour,
        int forecastMinutes,
        double peakIndex,
        String peakLevel,
        String patientAdvice,
        String managerAdvice
) {
}
