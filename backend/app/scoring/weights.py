"""Category weights for the overall score.

Security dominates because a missing TLS cert ruins everything else; performance
is the next-biggest contributor; infrastructure and hygiene are equal-weighted
tail contributors. The weights sum to 1.0 — if a future category is added, this
must be rebalanced.
"""

from app.checks.base import Category

CATEGORY_WEIGHTS: dict[Category, float] = {
    Category.SECURITY: 0.40,
    Category.PERFORMANCE: 0.30,
    Category.INFRASTRUCTURE: 0.15,
    Category.HYGIENE: 0.15,
}
