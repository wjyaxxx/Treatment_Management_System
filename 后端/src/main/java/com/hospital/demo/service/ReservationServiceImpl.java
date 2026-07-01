package com.hospital.demo.service;

import com.hospital.demo.domain.ReservationResult;
import com.hospital.demo.dto.ReserveRequest;
import com.hospital.demo.repository.SlotRepository;
import org.springframework.stereotype.Service;

import java.util.UUID;

@Service
public class ReservationServiceImpl implements ReservationService {
    private final SlotRepository slotRepository;

    public ReservationServiceImpl(SlotRepository slotRepository) {
        this.slotRepository = slotRepository;
    }

    @Override
    public ReservationResult reserve(ReserveRequest request) {
        long remaining = slotRepository.reserveAtomically(request.slotId(), request.patientId(), request.doctorId());
        if (remaining == -2) {
            return new ReservationResult(false, "该患者已经预约过该号源", 0, null);
        }
        if (remaining == -1) {
            return new ReservationResult(false, "号源已满", 0, null);
        }
        return new ReservationResult(true, "预约成功", (int) remaining, UUID.randomUUID().toString());
    }
}
