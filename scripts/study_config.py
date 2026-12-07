"""Frozen completion protocol; changing it requires a new named analysis run.

Exploratory additions to the original plan, specified before their results.
These settings are not optimized on INT/coverage correlations or evaluation loss.
"""

SEED = 42
DRAWS = 1000
RECEIVER_SMOOTHING = 10
TAIL_RESIDUAL_YARDS = 5.0
OPPORTUNITY_MINIMUM = 50
FOLDS = 3
# Penalized likelihood uses SUM loss, so this is a fixed prior precision, not
# a penalty multiplied by sample size. Identity effects receive stronger pooling.
CONTEXT_PENALTY = 2.0
IDENTITY_PENALTY = 10.0
MODEL_VARIANTS = ("pooled", "context", "context_separation", "context_realized")
MODEL_DRAWS = 200
NUMERIC_CONTEXT = ("passLength", "ydstogo", "yardline_100")
CATEGORICAL_CONTEXT = (
    "passer_gsis_id", "target_id", "receiver_route", "pff_manZone",
    "down", "offenseFormation", "receiverAlignment", "passLocationType",
    "receiver_motion", "playAction",
)
REALIZED_CONTEXT = ("timeToThrow", "qb_hit", "ftn_n_pass_rushers")
POSITIONING_VARIANTS = ("pooled", "context", "context_realized")
# Target choice uses each assigned receiver's own depth, never the actual pass
# depth to a different receiver. It never uses actual target status as a feature.
TARGET_NUMERIC = ("assigned_receiver_depth_at_release", "ydstogo", "yardline_100")
TARGET_CATEGORICAL = (
    "passer_gsis_id", "assigned_receiver_id", "assigned_receiver_route",
    "pff_manZone", "down", "offenseFormation", "receiverAlignment",
    "assigned_receiver_motion", "playAction",
)
BLOCKERS = {
    "independent_assigned_tracking_replication":
        "2023 receiver-CB responsibility and phase equivalence remain unverified.",
    "causal_QB_error_decomposition":
        "Retrospective worthy flags do not adjudicate causal responsibility.",
    "film_verified_responsibility": "Independent film judgments are unavailable.",
    "complete_coverage_snap_avoidance":
        "Recorded primary assignments are not a census of coverage opportunities.",
    "assignment_model_final_test":
        "Reserved; the existing validation distance-tail failure remains unresolved.",
}
