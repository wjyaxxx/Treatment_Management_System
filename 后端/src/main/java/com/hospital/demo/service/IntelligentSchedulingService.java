package com.hospital.demo.service;

import com.hospital.demo.dto.QueueForecastResult;
import com.hospital.demo.dto.RecommendationRequest;
import com.hospital.demo.dto.RecommendationResult;

public interface IntelligentSchedulingService {
    RecommendationResult recommend(RecommendationRequest request);

    QueueForecastResult forecast(int waitingPatients, int availableDoctors, int hour);
}
