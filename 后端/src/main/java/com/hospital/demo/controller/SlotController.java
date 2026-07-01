package com.hospital.demo.controller;

import com.hospital.demo.repository.SlotRepository;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/slots")
public class SlotController {
    private final SlotRepository slotRepository;

    public SlotController(SlotRepository slotRepository) {
        this.slotRepository = slotRepository;
    }

    @PostMapping("/{slotId}/seed")
    public Map<String, Object> seed(@PathVariable String slotId, @RequestParam int capacity) {
        slotRepository.seedSlot(slotId, capacity);
        return Map.of(
                "slotId", slotId,
                "capacity", capacity,
                "message", "seed ok"
        );
    }

    @GetMapping("/{slotId}")
    public Map<String, Object> snapshot(@PathVariable String slotId) {
        return slotRepository.snapshot(slotId);
    }
}
