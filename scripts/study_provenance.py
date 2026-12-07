"""Pin reusable stage outputs to their inputs, settings and numerical code."""

from hashlib import sha256

from validate_assignment_rules import PROJECT


def fingerprint(stage):
    names = {
        "positioning": ["study_positioning.py", "study_config.py", "coverage_route_uncertainty.py",
                        "coverage_context_uncertainty.py", "coverage_period_uncertainty_2025.py"],
        "contextual": ["study_contextual.py", "study_models.py", "study_config.py", "study_positioning.py"],
        "extended_positioning": ["study_coverage_sensitivity.py", "study_models.py", "study_contextual.py",
                                 "study_config.py", "study_positioning.py"],
    }[stage]
    paths = [PROJECT/"scripts"/name for name in names]
    paths += [PROJECT/"scripts/study_provenance.py", PROJECT/"scripts/prepare_study_inputs.py",
              PROJECT/"data/staging/study_completion_2022/metadata.json"]
    return {str(path.relative_to(PROJECT)): sha256(path.read_bytes()).hexdigest() for path in paths}


def verify_fingerprint(metadata):
    if not metadata.get("analysis_fingerprints"):
        raise ValueError("Cached stage lacks input/code fingerprints; rerun it")
    for relative, expected in metadata["analysis_fingerprints"].items():
        if sha256((PROJECT/relative).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Cached stage is stale: {relative}")
