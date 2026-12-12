"""Keep OpenVINO from sending usage telemetry.

`import openvino` (and so `import openvino_genai`) also imports `openvino.tools.ovc`, which sends a
Google Analytics event on every import unless `~/intel/openvino_telemetry` says "0". In
openvino-telemetry 2025.2 a missing file counts as consent.

Mentora keeps everything on the reader's machine, so before the first OpenVINO import it records "0"
in that file. It writes the file through the package's own OptInChecker instead of running Intel's
`opt_in_out --opt_out`, because opt_in_out itself sends a consent-change event. A file the user
already wrote is left alone; an explicit "1" only produces a warning.
"""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)

_checked = False


def decline_openvino_telemetry() -> None:
    """Record "no telemetry" for OpenVINO when the user has not chosen yet. Runs once per process."""
    global _checked
    if _checked:
        return
    _checked = True
    try:
        from openvino_telemetry.utils.opt_in_checker import ConsentCheckResult, OptInChecker  # type: ignore
    except ImportError:
        return  # without the telemetry package nothing can be sent
    try:
        checker = OptInChecker()
        state = checker.check(enable_opt_in_dialog=False)
        if state == ConsentCheckResult.NO_FILE:
            if checker.update_result(ConsentCheckResult.DECLINED):
                log.info("OpenVINO telemetry declined (%s = 0)", checker.consent_file())
            else:
                log.warning("could not write %s; OpenVINO may send usage telemetry", checker.consent_file())
        elif state == ConsentCheckResult.ACCEPTED:
            log.warning("OpenVINO telemetry is on because %s says 1; run `opt_in_out --opt_out` to turn it off",
                        checker.consent_file())
    except Exception:  # noqa: BLE001 - never block model loading on this
        log.warning("could not record the OpenVINO telemetry opt-out", exc_info=True)
