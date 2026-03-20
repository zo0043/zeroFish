import { describe, expect, it } from "vitest";

import { queryKeys } from "./query-keys";

describe("queryKeys", () => {
  it("creates stable event key factories", () => {
    expect(queryKeys.events.all).toEqual(["events"]);
    expect(queryKeys.events.lists()).toEqual(["events", "list"]);
    expect(queryKeys.events.list({ limit: 50 })).toEqual(["events", "list", { limit: 50 }]);
    expect(queryKeys.events.detail("evt-1")).toEqual(["events", "detail", "evt-1"]);
    expect(queryKeys.events.dashboard("evt-1")).toEqual(["events", "detail", "evt-1", "dashboard"]);
    expect(queryKeys.events.workbench("evt-1")).toEqual(["events", "detail", "evt-1", "workbench"]);
    expect(queryKeys.events.audit("evt-1")).toEqual(["events", "detail", "evt-1", "audit"]);
  });

  it("creates stable operation keys", () => {
    expect(queryKeys.operations.all).toEqual(["operations"]);
    expect(queryKeys.operations.detail("op-1")).toEqual(["operations", "detail", "op-1"]);
  });
});
