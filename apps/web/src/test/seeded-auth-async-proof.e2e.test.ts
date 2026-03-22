import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

type SeededAsyncProof = {
  reviewerEmail: string;
  outsiderEmail: string;
  workspaceSlug: string;
  canonicalRoute: string;
  chain: string;
  terminalProof: {
    reviewerUiStatus: string;
    outsiderAccess: string;
  };
};

const proofPath = process.env.ZEROFISH_ASYNC_PROOF_PATH;
const proofTest = proofPath ? it : it.skip;

describe("Wave 0 seeded auth async proof gate", () => {
  proofTest("validates the optional seeded async proof artifact", () => {
    expect(proofPath).toBeTruthy();

    const resolvedProofPath = resolve(proofPath!);

    expect(
      existsSync(resolvedProofPath),
      [
        "Set ZEROFISH_ASYNC_PROOF_PATH to a generated async proof artifact before running this gate.",
        `Missing proof file: ${resolvedProofPath}`,
      ].join(" "),
    ).toBe(true);

    const proof = JSON.parse(readFileSync(resolvedProofPath, "utf-8")) as SeededAsyncProof;

    expect(proof.reviewerEmail).toBe("reviewer@example.com");
    expect(proof.outsiderEmail).toBe("outsider@example.com");
    expect(proof.workspaceSlug).toBe("ws_demo");
    expect(proof.canonicalRoute).toBe("/operations/[operationId]");
    expect(proof.chain).toBe("request -> dispatch -> worker -> projection -> UI");
    expect(proof.terminalProof.reviewerUiStatus).toBe("completed");
    expect(proof.terminalProof.outsiderAccess).toBe("forbidden");
  });
});
