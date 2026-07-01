package com.hospital.demo.repository;

import java.util.Map;

public interface SlotRepository {
    long reserveAtomically(String slotId, String patientId, String doctorId);

    void seedSlot(String slotId, int capacity);

    Map<String, Object> snapshot(String slotId);
}
