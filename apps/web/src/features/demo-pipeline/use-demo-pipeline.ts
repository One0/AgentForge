"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  DEMO_PIPELINE_NODES,
  type NodeStatus,
  type PipelineNodeId,
} from "@/features/demo-pipeline/demo-data";

export type DemoRunState =
  | "idle"
  | "running"
  | "awaiting_approval"
  | "approved"
  | "rejected";

export interface DemoAuditEntry {
  id: number;
  eventType: string;
  outcome: "info" | "pending" | "approved" | "rejected";
  detail: string;
}

function createStatuses(firstStatus: NodeStatus): Record<PipelineNodeId, NodeStatus> {
  return {
    planner: firstStatus,
    architect: "pending",
    coder: "pending",
    security_qa: "pending",
    approval_gate: "pending",
  };
}

function createGateStatuses(gateStatus: NodeStatus): Record<PipelineNodeId, NodeStatus> {
  return {
    planner: "completed",
    architect: "completed",
    coder: "completed",
    security_qa: "completed",
    approval_gate: gateStatus,
  };
}

interface UseDemoPipelineOptions {
  stepDelayMs: number;
}

export function useDemoPipeline({ stepDelayMs }: UseDemoPipelineOptions) {
  const [runState, setRunState] = useState<DemoRunState>("idle");
  const [nodeStatuses, setNodeStatuses] = useState<Record<PipelineNodeId, NodeStatus>>(() =>
    createStatuses("pending"),
  );
  const [selectedNodeId, setSelectedNodeId] = useState<PipelineNodeId>("planner");
  const [auditEntries, setAuditEntries] = useState<ReadonlyArray<DemoAuditEntry>>([
    {
      id: 0,
      eventType: "demo.ready",
      outcome: "info",
      detail: "Ready to run a simulated 5-node workflow (no API key or network calls).",
    },
  ]);

  const stepIndexRef = useRef<number>(0);
  const timerRef = useRef<number | null>(null);
  const entryCounterRef = useRef<number>(1);

  const clearTimer = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearInterval(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const nextEntry = useCallback(
    (eventType: string, outcome: DemoAuditEntry["outcome"], detail: string): DemoAuditEntry => {
      const id = entryCounterRef.current;
      entryCounterRef.current += 1;
      return { id, eventType, outcome, detail };
    },
    [],
  );

  useEffect(() => clearTimer, [clearTimer]);

  const startRun = useCallback(() => {
    clearTimer();
    stepIndexRef.current = 0;
    setNodeStatuses(createStatuses("running"));
    setSelectedNodeId("planner");
    setRunState("running");
    setAuditEntries([
      nextEntry(
        "pipeline.started",
        "info",
        "[DEMO] Started simulated 5-node orchestration workflow.",
      ),
    ]);

    timerRef.current = window.setInterval(() => {
      const currentIndex = stepIndexRef.current;
      const nextIndex = currentIndex + 1;
      const prevNode = DEMO_PIPELINE_NODES[currentIndex];
      const nextNode = DEMO_PIPELINE_NODES[nextIndex];

      if (!prevNode || !nextNode) {
        clearTimer();
        return;
      }

      stepIndexRef.current = nextIndex;
      setSelectedNodeId(nextNode.id);

      if (nextNode.id === "approval_gate") {
        clearTimer();
        setNodeStatuses(createGateStatuses("awaiting_approval"));
        setRunState("awaiting_approval");
        setAuditEntries((entries) => [
          ...entries,
          nextEntry(
            "approval.requested",
            "pending",
            "[DEMO] Paused at Approval Gate — waiting for simulated human decision.",
          ),
        ]);
        return;
      }

      setNodeStatuses((current) => ({
        ...current,
        [prevNode.id]: "completed",
        [nextNode.id]: "running",
      }));
      setAuditEntries((entries) => [
        ...entries,
        nextEntry(
          "node.completed",
          "info",
          `[DEMO] ${prevNode.title} completed (simulated ${prevNode.estimatedTokens} tokens).`,
        ),
      ]);
    }, stepDelayMs);
  }, [clearTimer, nextEntry, stepDelayMs]);

  const jumpToApprovalGate = useCallback(() => {
    clearTimer();
    stepIndexRef.current = DEMO_PIPELINE_NODES.length - 1;
    setNodeStatuses(createGateStatuses("awaiting_approval"));
    setSelectedNodeId("approval_gate");
    setRunState("awaiting_approval");
    setAuditEntries((entries) => [
      ...entries,
      nextEntry(
        "approval.requested",
        "pending",
        "[DEMO] Fast-forwarded to Approval Gate for inspection.",
      ),
    ]);
  }, [clearTimer, nextEntry]);

  const approveGate = useCallback(() => {
    if (runState !== "awaiting_approval") {
      return;
    }
    clearTimer();
    setNodeStatuses(createGateStatuses("completed"));
    setRunState("approved");
    setSelectedNodeId("approval_gate");
    setAuditEntries((entries) => [
      ...entries,
      nextEntry(
        "approval.simulated_approved",
        "approved",
        "[DEMO] Approved by owner (simulation only — zero git or DB mutations).",
      ),
    ]);
  }, [clearTimer, nextEntry, runState]);

  const rejectGate = useCallback(() => {
    if (runState !== "awaiting_approval") {
      return;
    }
    clearTimer();
    setNodeStatuses(createGateStatuses("rejected"));
    setRunState("rejected");
    setSelectedNodeId("approval_gate");
    setAuditEntries((entries) => [
      ...entries,
      nextEntry(
        "approval.simulated_rejected",
        "rejected",
        "[DEMO] Rejected by owner — simulated workflow halted safely.",
      ),
    ]);
  }, [clearTimer, nextEntry, runState]);

  const reset = useCallback(() => {
    clearTimer();
    stepIndexRef.current = 0;
    setNodeStatuses(createStatuses("pending"));
    setSelectedNodeId("planner");
    setRunState("idle");
    setAuditEntries([
      nextEntry(
        "demo.reset",
        "info",
        "Demo pipeline reset. No local files, Git state, or DB rows were modified.",
      ),
    ]);
  }, [clearTimer, nextEntry]);

  return {
    runState,
    nodeStatuses,
    selectedNodeId,
    setSelectedNodeId,
    auditEntries,
    startRun,
    jumpToApprovalGate,
    approveGate,
    rejectGate,
    reset,
  };
}
