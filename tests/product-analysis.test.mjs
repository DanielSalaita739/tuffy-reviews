
import test from "node:test";
import assert from "node:assert/strict";

import {
  createProductAnalysis,
  reviewCountSummary
} from "../extension/product-analysis.mjs";

import {
  createProductSelection
} from "../extension/product-selection.mjs";

import {
  createProductReviews
} from "../extension/product-reviews.mjs";


// =========================================================
// TEST DATA AND HELPERS
// =========================================================

const findings = id => ({
  productId: id,
  productName: `Product ${id}`,
  summary: `Summary ${id}`,
  sentiment: "mixed",
  confidence: "low",
  trustScore: 60,
  suspiciousReviewPercentage: 20,
  totalReviews: 1,
  pros: ["Provided pro"],
  cons: ["Provided con"],
  isSample: false
});

const product = id => ({
  productId: id,
  productName: `Product ${id}`,
  isDemo: id === "DEMO"
});

const tick = () =>
  new Promise(resolve => setImmediate(resolve));

function deferred() {
  let resolve;
  let reject;

  const promise = new Promise((yes, no) => {
    resolve = yes;
    reject = no;
  });

  return { promise, resolve, reject };
}

function setup(loader = async id => findings(id)) {
  const selection = createProductSelection(product);
  const analysis = createProductAnalysis(selection, loader);

  return { selection, analysis };
}


// =========================================================
// SPRINT 5: ANALYSIS DATA AND EXPLANATION FIELDS
// =========================================================

test(
  "analysis uses the selected ID and retains supplied findings and count",
  async () => {
    const calls = [];

    const { selection, analysis } = setup(async id => {
      calls.push(id);
      return findings(id);
    });

    await selection.select("REAL");
    await tick();

    assert.deepEqual(calls, ["REAL"]);

    assert.equal(
      analysis.getState().status,
      "ready"
    );

    // Sprint 5:
    // Original Review Intelligence findings are preserved.
    // Missing explanation fields receive safe defaults.
    assert.deepEqual(
      analysis.getState().analysis,
      {
        ...findings("REAL"),
        trustScoreBreakdown: [],
        confidenceExplanation: null,
        reviewResults: []
      }
    );
  }
);


// =========================================================
// SAMPLE ANALYSIS VALIDATION
// =========================================================

test(
  "a real product rejects explicitly sample analysis even with a matching ID",
  async () => {
    const { selection, analysis } = setup(
      async id => ({
        ...findings(id),
        isSample: true
      })
    );

    await selection.select("REAL");
    await tick();

    assert.equal(
      analysis.getState().status,
      "error"
    );

    assert.equal(
      analysis.getState().analysis,
      null
    );

    assert.match(
      analysis.getState().error,
      /Sample analysis cannot/
    );

    await selection.select("DEMO");
    await tick();

    assert.equal(
      analysis.getState().analysis.isSample,
      true
    );
  }
);


// =========================================================
// WRONG PRODUCT AND RETRY
// =========================================================

test(
  "wrong-product analysis is rejected and retry recovers",
  async () => {
    let wrong = true;

    const { selection, analysis } = setup(
      id => findings(wrong ? "OTHER" : id)
    );

    await selection.select("REAL");
    await tick();

    assert.equal(
      analysis.getState().status,
      "error"
    );

    assert.equal(
      analysis.getState().analysis,
      null
    );

    wrong = false;

    await analysis.retry();

    assert.equal(
      analysis.getState().status,
      "ready"
    );

    assert.equal(
      analysis.getState().analysis.productId,
      "REAL"
    );
  }
);


// =========================================================
// API ERROR HANDLING
// =========================================================

for (const status of [404, 503]) {
  test(
    `analysis ${status} keeps saved reviews available independently`,
    async () => {
      const { selection, analysis } = setup(
        async () => {
          throw Object.assign(
            new Error("Unavailable"),
            { status }
          );
        }
      );

      const reviews = createProductReviews(
        selection,
        async id => ({
          productId: id,
          reviews: [
            {
              reviewId: "R1",
              productId: id,
              text: "Controlled review"
            }
          ]
        })
      );

      await selection.select("REAL");
      await tick();

      assert.equal(
        analysis.getState().status,
        status === 404 ? "empty" : "error"
      );

      assert.equal(
        analysis.getState().analysis,
        null
      );

      assert.equal(
        reviews.getState().status,
        "ready"
      );

      assert.equal(
        reviews.getState().reviews.length,
        1
      );

      assert.equal(
        reviewCountSummary(
          reviews.getState(),
          analysis.getState()
        ),
        "Saved reviews: 1. Reviews used in analysis: unavailable."
      );
    }
  );
}


// =========================================================
// REVIEW FAILURE INDEPENDENCE
// =========================================================

test(
  "review failure does not prevent available analysis from loading",
  async () => {
    const { selection, analysis } = setup();

    const reviews = createProductReviews(
      selection,
      async () => {
        throw new Error("Review service unavailable");
      }
    );

    await selection.select("REAL");
    await tick();

    assert.equal(
      analysis.getState().status,
      "ready"
    );

    assert.equal(
      reviews.getState().status,
      "error"
    );

    assert.equal(
      reviewCountSummary(
        reviews.getState(),
        analysis.getState()
      ),
      "Saved reviews: unavailable. Reviews used in analysis: 1."
    );
  }
);


// =========================================================
// ASYNCHRONOUS PRODUCT SWITCHING
// =========================================================

for (const outcome of ["success", "failure"]) {
  test(
    `late old analysis ${outcome} cannot replace the next product`,
    async () => {
      const pending = deferred();

      const { selection, analysis } = setup(
        id =>
          id === "OLD"
            ? pending.promise
            : findings(id)
      );

      await selection.select("OLD");

      const next = selection.select("NEW");

      assert.equal(
        analysis.getState().analysis,
        null
      );

      await next;
      await tick();

      if (outcome === "success") {
        pending.resolve(findings("OLD"));
      } else {
        pending.reject(new Error("Old failure"));
      }

      await tick();

      assert.equal(
        analysis.getState().analysis.productId,
        "NEW"
      );
    }
  );
}


// =========================================================
// BACK NAVIGATION
// =========================================================

test(
  "Back cancels pending analysis and removes the product context",
  async () => {
    const pending = deferred();

    const { selection, analysis } = setup(
      () => pending.promise
    );

    await selection.select("REAL");

    selection.clear();

    pending.resolve(findings("REAL"));
    await tick();

    assert.equal(
      analysis.getState().status,
      "idle"
    );

    assert.equal(
      analysis.getState().analysis,
      null
    );

    assert.equal(
      analysis.getState().productId,
      null
    );
  }
);


// =========================================================
// RETRY AND DISPOSAL
// =========================================================

test(
  "retry clears stale findings while loading, and disposal stops further requests",
  async () => {
    const pending = deferred();
    let calls = 0;

    const { selection, analysis } = setup(
      id =>
        ++calls === 1
          ? findings(id)
          : pending.promise
    );

    await selection.select("REAL");
    await tick();

    const loading = analysis.retry();

    assert.equal(
      analysis.getState().status,
      "loading"
    );

    assert.equal(
      analysis.getState().analysis,
      null
    );

    analysis.dispose();

    pending.resolve(findings("REAL"));

    await loading;
    await selection.select("OTHER");
    await analysis.retry();

    assert.equal(calls, 2);
  }
);


// =========================================================
// REVIEW COUNT COMPARISON
// =========================================================

test(
  "counts distinguish saved reviews, analyzed reviews, zero, and unknown",
  () => {
    const reviews = {
      status: "ready",
      productId: "A",
      reviews: [{}, {}]
    };

    const analysis = {
      status: "ready",
      productId: "A",
      analysis: findings("A")
    };

    // Saved reviews and analysis counts may differ.
    assert.match(
      reviewCountSummary(reviews, analysis),
      /Saved reviews: 2\. Reviews used in analysis: 1\..*different count/
    );

    // Matching counts.
    assert.equal(
      reviewCountSummary(
        {
          ...reviews,
          reviews: [{}]
        },
        analysis
      ),
      "Saved reviews: 1. Reviews used in analysis: 1."
    );

    // No saved reviews.
    assert.match(
      reviewCountSummary(
        {
          ...reviews,
          status: "empty",
          reviews: []
        },
        analysis
      ),
      /Saved reviews: 0/
    );

    // Unknown analysis count.
    assert.match(
      reviewCountSummary(
        reviews,
        {
          ...analysis,
          analysis: {
            totalReviews: null
          }
        }
      ),
      /analysis: unavailable/
    );

    // Different selected products.
    assert.equal(
      reviewCountSummary(
        reviews,
        {
          ...analysis,
          productId: "B"
        }
      ),
      ""
    );

    // No selected product.
    assert.equal(
      reviewCountSummary(
        { productId: null },
        { productId: null }
      ),
      ""
    );
  }
);
