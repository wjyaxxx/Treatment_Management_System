package com.hospital.demo.controller;

import com.hospital.demo.dto.QueueForecastResult;
import com.hospital.demo.dto.RecommendationRequest;
import com.hospital.demo.dto.RecommendationResult;
import com.hospital.demo.service.IntelligentSchedulingService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@Validated
@RestController
@RequestMapping("/api/intelligent")
public class IntelligentSchedulingController {
    private final IntelligentSchedulingService intelligentSchedulingService;

    public IntelligentSchedulingController(IntelligentSchedulingService intelligentSchedulingService) {
        this.intelligentSchedulingService = intelligentSchedulingService;
    }

    @PostMapping("/recommendations")
    public RecommendationResult recommend(@Valid @RequestBody RecommendationRequest request) {
        return intelligentSchedulingService.recommend(request);
    }

    @GetMapping("/queue-forecast")
    public QueueForecastResult forecast(
            @RequestParam @Min(0) int waitingPatients,
            @RequestParam @Min(1) int availableDoctors,
            @RequestParam @Min(0) @Max(23) int hour
    ) {
        return intelligentSchedulingService.forecast(waitingPatients, availableDoctors, hour);
    }
}
