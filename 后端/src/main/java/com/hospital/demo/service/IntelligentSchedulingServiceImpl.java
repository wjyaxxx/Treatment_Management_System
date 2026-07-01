package com.hospital.demo.service;

import com.hospital.demo.domain.RecommendedSlot;
import com.hospital.demo.domain.ScheduleCandidate;
import com.hospital.demo.dto.QueueForecastResult;
import com.hospital.demo.dto.RecommendationRequest;
import com.hospital.demo.dto.RecommendationResult;
import org.springframework.stereotype.Service;

import java.util.Comparator;
import java.util.List;

@Service
public class IntelligentSchedulingServiceImpl implements IntelligentSchedulingService {
    private static final int AVG_VISIT_MINUTES = 8;

    @Override
    public RecommendationResult recommend(RecommendationRequest request) {
        List<ScheduleCandidate> candidates = mockCandidates(request.departmentId());
        List<RecommendedSlot> recommendedSlots = candidates.stream()
                .map(candidate -> toRecommendedSlot(candidate, request.preferredPeriod(), request.symptomLevel()))
                .sorted(Comparator.comparingDouble(RecommendedSlot::score).reversed())
                .limit(3)
                .toList();

        return new RecommendationResult(
                request.patientId(),
                request.departmentId(),
                "ExplainableScore-V1: 候诊时间、余号容量、高峰指数、医生负荷、患者偏好综合评分",
                recommendedSlots
        );
    }

    @Override
    public QueueForecastResult forecast(int waitingPatients, int availableDoctors, int hour) {
        double peakIndex = peakIndex(hour);
        int baseMinutes = (int) Math.ceil(waitingPatients * AVG_VISIT_MINUTES / (double) availableDoctors);
        int forecastMinutes = (int) Math.ceil(baseMinutes * peakIndex);
        String peakLevel = peakLevel(forecastMinutes, peakIndex);

        return new QueueForecastResult(
                waitingPatients,
                availableDoctors,
                hour,
                forecastMinutes,
                round(peakIndex),
                peakLevel,
                patientAdvice(forecastMinutes, peakLevel),
                managerAdvice(forecastMinutes, peakLevel)
        );
    }

    private RecommendedSlot toRecommendedSlot(ScheduleCandidate candidate, String preferredPeriod, int symptomLevel) {
        double score = 100;
        score -= candidate.estimatedWaitingMinutes() * 0.9;
        score -= candidate.peakIndex() * 12;
        score -= candidate.doctorLoad() * 18;
        score += Math.min(candidate.remaining(), 20) * 1.2;
        score += candidate.satisfactionRate() * 10;
        score += symptomLevel >= 4 ? 8 : 0;
        score += candidate.timeSlot().contains(preferredPeriod) ? 6 : 0;

        return new RecommendedSlot(
                candidate.slotId(),
                candidate.doctorId(),
                candidate.doctorName(),
                candidate.roomName(),
                candidate.timeSlot(),
                candidate.estimatedWaitingMinutes(),
                candidate.remaining(),
                round(score),
                reasons(candidate, preferredPeriod)
        );
    }

    private List<String> reasons(ScheduleCandidate candidate, String preferredPeriod) {
        return List.of(
                "预计候诊约 " + candidate.estimatedWaitingMinutes() + " 分钟",
                candidate.remaining() >= 10 ? "当前余号较充足" : "号源较紧张，建议尽快确认",
                candidate.peakIndex() < 1.2 ? "该时段避开门诊高峰" : "该时段存在一定高峰压力",
                candidate.timeSlot().contains(preferredPeriod) ? "匹配患者偏好时段" : "作为相邻可选时段"
        );
    }

    private List<ScheduleCandidate> mockCandidates(String departmentId) {
        String prefix = departmentId.toUpperCase();
        return List.of(
                new ScheduleCandidate(prefix + "-A-0900", "D1001", "李明", "一诊室", "上午 09:00-09:30", 18, 16, 0.62, 1.25, 0.93),
                new ScheduleCandidate(prefix + "-B-1030", "D1002", "王洁", "二诊室", "上午 10:30-11:00", 32, 7, 0.81, 1.55, 0.91),
                new ScheduleCandidate(prefix + "-C-1430", "D1003", "赵宁", "三诊室", "下午 14:30-15:00", 12, 22, 0.48, 0.95, 0.96),
                new ScheduleCandidate(prefix + "-D-1600", "D1004", "陈远", "五诊室", "下午 16:00-16:30", 9, 12, 0.52, 0.9, 0.9)
        );
    }

    private double peakIndex(int hour) {
        if (hour >= 8 && hour <= 10) {
            return 1.55;
        }
        if (hour >= 14 && hour <= 15) {
            return 1.25;
        }
        if (hour >= 11 && hour <= 12) {
            return 1.1;
        }
        return 0.9;
    }

    private String peakLevel(int forecastMinutes, double peakIndex) {
        if (forecastMinutes >= 60 || peakIndex >= 1.5) {
            return "高";
        }
        if (forecastMinutes >= 30 || peakIndex >= 1.2) {
            return "中";
        }
        return "低";
    }

    private String patientAdvice(int forecastMinutes, String peakLevel) {
        if ("高".equals(peakLevel)) {
            return "当前候诊压力较高，建议选择系统推荐的低峰时段或接受自动改约提醒";
        }
        if ("中".equals(peakLevel)) {
            return "当前存在一定等待，建议优先选择余号充足的相邻时段";
        }
        return "当前候诊压力较低，适合预约";
    }

    private String managerAdvice(int forecastMinutes, String peakLevel) {
        if ("高".equals(peakLevel)) {
            return "建议开放备用诊室、安排机动医生或减少该时段新增号源";
        }
        if ("中".equals(peakLevel)) {
            return "建议观察候诊队列变化，并在患者端提示错峰预约";
        }
        return "门诊运行平稳，维持当前排班";
    }

    private double round(double value) {
        return Math.round(value * 100) / 100.0;
    }
}
