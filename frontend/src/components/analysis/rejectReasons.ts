// Ablehnungsgruende der Schnellwahl (G2), in Anzeigereihenfolge. Eigene Datei, damit Tests den API-Client mocken koennen.
import type { AiRejectReason } from "../../api/client";

export const AI_REJECT_REASONS: readonly AiRejectReason[] = ["wrong", "duplicate", "irrelevant", "no_source"];
