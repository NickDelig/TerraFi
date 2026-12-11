import { createElement } from "react";
import { act, create, type ReactTestRenderer } from "react-test-renderer";
import { describe, expect, it } from "vitest";
import { SnappiProvider, useSnappi } from "../store";
import { AiProvider, useAi } from "../../../components/snappi/ai";
import { projectScore } from "../forecast";

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });

describe("live provider transaction / preference separation", () => {
  it("saving and undoing changes only the simulated forecast, while Pay awards points", async () => {
    let captured: { bank: ReturnType<typeof useSnappi>; ai: ReturnType<typeof useAi> } | undefined;
    function Probe() {
      captured = { bank: useSnappi(), ai: useAi() };
      return null;
    }
    function state() {
      if (!captured) throw new Error("Providers not mounted");
      return captured;
    }
    let renderer: ReactTestRenderer | undefined;
    await act(async () => {
      renderer = create(
        createElement(SnappiProvider, null, createElement(AiProvider, null, createElement(Probe))),
      );
    });
    const before = state().bank;
    const baseline = projectScore(before.transactions, false, []);
    await act(async () => {
      state().ai.applySwap("fashion");
      state().ai.applySwap("fashion");
    });
    expect(state().ai.applied).toEqual(["fashion"]);
    expect(projectScore(state().bank.transactions, false, state().ai.applied)).toBeGreaterThan(
      baseline,
    );
    expect(state().bank.transactions).toEqual(before.transactions);
    expect(state().bank.score).toBe(742);
    expect(state().bank.snappies).toBe(1284);
    expect(state().bank.paymentsBalance).toBe(2165.16);
    await act(async () => {
      state().ai.undoSwap("fashion");
    });
    expect(projectScore(state().bank.transactions, false, state().ai.applied)).toBe(baseline);
    expect(state().bank.transactions).toHaveLength(7);
    const preview = state().bank.previewPurchase("ecowear", 60);
    await act(async () => {
      state().bank.addPurchase("ecowear", 60);
    });
    expect(state().bank.transactions).toHaveLength(8);
    expect(state().bank.snappies).toBe(1290);
    expect(state().bank.score).toBe(742 + preview.esgDelta);
    expect(state().bank.lastEarn?.esgDelta).toBe(preview.esgDelta);
    expect(state().bank.paymentsBalance).toBe(2105.16);
    await act(async () => {
      renderer?.unmount();
    });
  });
});
