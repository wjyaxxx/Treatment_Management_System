package com.hospital.demo.controller;

import com.hospital.demo.domain.ReservationResult;
import com.hospital.demo.dto.ReserveRequest;
import com.hospital.demo.service.ReservationService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/reservations")
public class ReservationController {
    private final ReservationService reservationService;

    public ReservationController(ReservationService reservationService) {
        this.reservationService = reservationService;
    }

    @PostMapping
    public ReservationResult reserve(@Valid @RequestBody ReserveRequest request) {
        return reservationService.reserve(request);
    }
}
