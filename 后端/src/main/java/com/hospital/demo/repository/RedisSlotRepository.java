package com.hospital.demo.repository;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Repository;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Repository
public class RedisSlotRepository implements SlotRepository {
    private static final String KEY_PREFIX = "hospital:slot:";

    private final StringRedisTemplate redisTemplate;
    private final DefaultRedisScript<Long> reserveScript;

    public RedisSlotRepository(StringRedisTemplate redisTemplate) {
        this.redisTemplate = redisTemplate;
        this.reserveScript = new DefaultRedisScript<>();
        this.reserveScript.setResultType(Long.class);
        this.reserveScript.setScriptText("""
                local stockKey = KEYS[1]
                local bookedKey = KEYS[2]
                local patientKey = KEYS[3]
                local patientId = ARGV[1]
                local doctorId = ARGV[2]

                if redis.call('EXISTS', patientKey) == 1 then
                  return -2
                end

                local remaining = tonumber(redis.call('GET', stockKey) or '0')
                if remaining <= 0 then
                  return -1
                end

                redis.call('DECR', stockKey)
                local reservationId = doctorId .. ':' .. patientId .. ':' .. redis.sha1hex(patientId .. doctorId .. tostring(redis.call('TIME')[2]))
                redis.call('SET', patientKey, reservationId)
                redis.call('HSET', bookedKey, patientId, reservationId)
                return remaining - 1
                """);
    }

    @Override
    public long reserveAtomically(String slotId, String patientId, String doctorId) {
        String stockKey = key(slotId, "stock");
        String bookedKey = key(slotId, "booked");
        String patientKey = key(slotId, "patient", patientId);
        Long result = redisTemplate.execute(
                reserveScript,
                List.of(stockKey, bookedKey, patientKey),
                patientId,
                doctorId
        );
        return result == null ? -1 : result;
    }

    @Override
    public void seedSlot(String slotId, int capacity) {
        redisTemplate.opsForValue().set(key(slotId, "stock"), String.valueOf(capacity));
        redisTemplate.delete(key(slotId, "booked"));
    }

    @Override
    public Map<String, Object> snapshot(String slotId) {
        Map<String, Object> map = new HashMap<>();
        map.put("stock", redisTemplate.opsForValue().get(key(slotId, "stock")));
        map.put("booked", redisTemplate.opsForHash().entries(key(slotId, "booked")));
        return map;
    }

    private String key(String slotId, String suffix) {
        return KEY_PREFIX + slotId + ':' + suffix;
    }

    private String key(String slotId, String suffix, String patientId) {
        return KEY_PREFIX + slotId + ':' + suffix + ':' + patientId;
    }
}
