import Foundation

/// Pure MIT-licensed FSRS-5 spaced repetition engine with 3-hour intra-day consolidation step.
struct FSRSCard {
    var state: Int       // 0=new, 1=learning (3h step), 2=review, 3=relearning
    var stability: Double
    var difficulty: Double
    var reps: Int
    var lapses: Int
    var dueTs: Double
    var lastReviewTs: Double
}

struct FSRSResult {
    var card: FSRSCard
    var nextLabel: String
}

enum FSRS {
    // Standard FSRS-5 default weights (19 params)
    static let w: [Double] = [
        0.40255, 1.18385, 3.173, 15.69105,
        7.1949, 0.5345, 1.4604, 0.0046,
        1.54575, 0.1192, 1.01925, 1.9395,
        0.11, 0.29605, 2.2698, 0.2315,
        2.9898, 0.51655, 0.6621
    ]
    static let requestRetention: Double = 0.90
    static let decay: Double = -0.5
    static let factor: Double = 19.0 / 81.0
    static let intraDayStepSec: Double = 3.0 * 3600.0 // 3-hour consolidation step

    static func clampD(_ d: Double) -> Double {
        return min(10.0, max(1.0, d))
    }

    static func initDifficulty(_ rating: Int) -> Double {
        return clampD(w[4] - exp(w[5] * Double(rating - 1)) + 1.0)
    }

    static func initStability(_ rating: Int) -> Double {
        let idx = max(0, min(3, rating - 1))
        return max(0.1, w[idx])
    }

    static func retrievability(elapsedDays: Double, stability: Double) -> Double {
        guard stability > 0 else { return 0.9 }
        return pow(1.0 + factor * max(0.0, elapsedDays) / stability, decay)
    }

    static func nextIntervalDays(_ stability: Double) -> Double {
        let ivl = (stability / factor) * (pow(requestRetention, 1.0 / decay) - 1.0)
        return max(1.0, min(3650.0, round(ivl)))
    }

    static func nextDifficulty(_ d: Double, rating: Int) -> Double {
        let nextD = d - w[6] * Double(rating - 3)
        let meanReverted = w[7] * initDifficulty(4) + (1.0 - w[7]) * nextD
        return clampD(meanReverted)
    }

    static func nextRecallStability(d: Double, s: Double, r: Double, rating: Int) -> Double {
        let hardPenalty = (rating == 2) ? w[15] : 1.0
        let easyBonus = (rating == 4) ? w[16] : 1.0
        let mult = exp(w[8]) * (11.0 - d) * pow(s, -w[9]) * (exp((1.0 - r) * w[10]) - 1.0) * hardPenalty * easyBonus
        return max(0.1, s * (1.0 + mult))
    }

    static func nextForgetStability(d: Double, s: Double, r: Double) -> Double {
        let sf = w[11] * pow(d, -w[12]) * (pow(s + 1.0, w[13]) - 1.0) * exp((1.0 - r) * w[14])
        return max(0.1, min(s, sf))
    }

    static func formatInterval(seconds: Double) -> String {
        if seconds < 3600 {
            let m = max(1, Int(round(seconds / 60.0)))
            return "\(m) 分钟后"
        }
        if seconds < 86400 {
            let h = max(1, Int(round(seconds / 3600.0)))
            return "\(h) 小时后"
        }
        let days = Int(round(seconds / 86400.0))
        if days < 30 { return "\(days) 天后" }
        if days < 365 { return "\(max(1, Int(round(Double(days) / 30.0)))) 个月后" }
        return String(format: "%.1f 年后", Double(days) / 365.0)
    }

    /// Schedule next review given rating: 1=Again, 2=Hard, 3=Good, 4=Easy
    static func schedule(_ card: FSRSCard, rating: Int, now: Double = Date().timeIntervalSince1970) -> FSRSResult {
        let r = max(1, min(4, rating))
        var c = card
        let elapsedDays: Double = (c.lastReviewTs > 0) ? max(0.0, (now - c.lastReviewTs) / 86400.0) : 0.0

        if c.state == 0 {
            // Brand new word graduating from Learn -> 3-hour intra-day consolidation step!
            c.difficulty = initDifficulty(r)
            c.stability = initStability(r)
            c.reps += 1
            c.lastReviewTs = now
            if r == 1 {
                c.lapses += 1
                c.state = 1
                c.dueTs = now + 600.0 // 10 mins
                return FSRSResult(card: c, nextLabel: "10 分钟后")
            }
            c.state = 1
            c.dueTs = now + intraDayStepSec // 3 hours consolidation
            return FSRSResult(card: c, nextLabel: "3 小时后")
        }

        if c.state == 1 || c.state == 3 {
            // Finishing 3-hour consolidation or relearning -> graduate to Review!
            c.reps += 1
            c.lastReviewTs = now
            if r == 1 {
                c.lapses += 1
                c.state = 3
                c.stability = max(0.2, c.stability * 0.5)
                c.dueTs = now + 1800.0 // 30 mins
                return FSRSResult(card: c, nextLabel: "30 分钟后")
            }
            c.state = 2
            let d = (c.difficulty > 0) ? nextDifficulty(c.difficulty, rating: r) : initDifficulty(r)
            let s = (c.stability > 0) ? c.stability : initStability(r)
            c.difficulty = d
            c.stability = max(1.0, s * (r == 2 ? 0.85 : 1.0))
            let ivlDays = nextIntervalDays(c.stability)
            let ivlSec = ivlDays * 86400.0
            c.dueTs = now + ivlSec
            return FSRSResult(card: c, nextLabel: formatInterval(seconds: ivlSec))
        }

        // Standard FSRS-5 Review state (state == 2)
        c.reps += 1
        c.lastReviewTs = now
        let ret = retrievability(elapsedDays: elapsedDays, stability: max(0.1, c.stability))
        c.difficulty = nextDifficulty(c.difficulty > 0 ? c.difficulty : 5.0, rating: r)
        if r == 1 {
            c.lapses += 1
            c.state = 3
            c.stability = nextForgetStability(d: c.difficulty, s: max(0.1, c.stability), r: ret)
            c.dueTs = now + intraDayStepSec // 3-hour relearning consolidation
            return FSRSResult(card: c, nextLabel: "3 小时后")
        } else {
            c.state = 2
            c.stability = nextRecallStability(d: c.difficulty, s: max(0.1, c.stability), r: ret, rating: r)
            let ivlDays = nextIntervalDays(c.stability)
            let ivlSec = ivlDays * 86400.0
            c.dueTs = now + ivlSec
            return FSRSResult(card: c, nextLabel: formatInterval(seconds: ivlSec))
        }
    }
}
