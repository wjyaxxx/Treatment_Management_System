package com.hospital.demo.service;

import com.hospital.demo.domain.ReservationResult;
import com.hospital.demo.dto.ReserveRequest;

public interface ReservationService {
    ReservationResult reserve(ReserveRequest request);
}
