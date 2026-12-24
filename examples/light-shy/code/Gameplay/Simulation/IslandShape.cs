using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Where things can stand: inside the oval shore and outside the tower.</summary>
    public sealed class IslandShape
    {
        private const float Skin = 0.001f;
        private const int BisectionSteps = 24;

        private readonly IslandLayout _layout;

        public IslandShape(IslandLayout layout) => _layout = layout;

        /// <summary>Distance to the shore; negative in the sea.</summary>
        public float ShoreClearance(Vector2 point)
        {
            var half = _layout.size * 0.5f;
            var distance = Vector2.Distance(point, NearestShorePoint(point));
            var x = point.x / half.x;
            var y = point.y / half.y;
            return x * x + y * y <= 1f ? distance : -distance;
        }

        /// <summary>
        /// How far something can go in a straight line before the shore or tower stops it. The area inside a shore
        /// margin is convex, so if the end is inside, the whole way is.
        /// </summary>
        public float Travel(Vector2 from, Vector2 direction, float distance, float shoreMargin, float bodyRadius)
        {
            var travel = Mathf.Min(distance, DistanceToTower(from, direction, bodyRadius));
            if (ShoreClearance(from + direction * travel) >= shoreMargin) return travel;

            var inside = 0f;
            var outside = travel;
            for (var i = 0; i < BisectionSteps; i++)
            {
                var middle = (inside + outside) * 0.5f;
                if (ShoreClearance(from + direction * middle) >= shoreMargin) inside = middle;
                else outside = middle;
            }
            return inside;
        }

        /// <summary>Moves one step, sliding along the shore and tower. Stays put when wedged between them.</summary>
        public Vector2 Slide(Vector2 from, Vector2 step, float shoreMargin, float bodyRadius)
        {
            var towerDistance = _layout.towerRadius + bodyRadius;
            var target = from + step;
            for (var i = 0; i < 4; i++)
            {
                var clearance = ShoreClearance(target);
                if (clearance < shoreMargin)
                {
                    var shore = NearestShorePoint(target);
                    var inward = clearance > 0f ? target - shore : shore - target;
                    if (inward.sqrMagnitude < 1e-10f) inward = -target;
                    target = shore + inward.normalized * (shoreMargin + Skin * 0.5f);
                }

                var fromTower = target - _layout.towerPosition;
                if (fromTower.magnitude < towerDistance)
                    target = _layout.towerPosition + fromTower.normalized * (towerDistance + Skin * 0.5f);

                if (ShoreClearance(target) >= shoreMargin && Vector2.Distance(target, _layout.towerPosition) >= towerDistance)
                    return target;
            }
            return from;
        }

        private float DistanceToTower(Vector2 from, Vector2 direction, float bodyRadius)
        {
            var toTower = _layout.towerPosition - from;
            var along = Vector2.Dot(toTower, direction);
            if (along <= 0f) return float.MaxValue;
            var radius = _layout.towerRadius + bodyRadius + Skin;
            var missSquared = toTower.sqrMagnitude - along * along;
            if (missSquared >= radius * radius) return float.MaxValue;
            return Mathf.Max(0f, along - Mathf.Sqrt(radius * radius - missSquared));
        }

        // Nearest point on an ellipse, by repeatedly fitting a circle to the curve around the current guess.
        private Vector2 NearestShorePoint(Vector2 point)
        {
            var a = _layout.size.x * 0.5f;
            var b = _layout.size.y * 0.5f;
            var px = Mathf.Abs(point.x);
            var py = Mathf.Abs(point.y);
            var t = new Vector2(0.70710678f, 0.70710678f);
            for (var i = 0; i < 6; i++)
            {
                var centre = new Vector2((a * a - b * b) * t.x * t.x * t.x / a, (b * b - a * a) * t.y * t.y * t.y / b);
                var radius = (new Vector2(a * t.x, b * t.y) - centre).magnitude;
                var toPoint = new Vector2(px, py) - centre;
                var length = Mathf.Max(toPoint.magnitude, 1e-6f);
                t.x = Mathf.Clamp01((toPoint.x * radius / length + centre.x) / a);
                t.y = Mathf.Clamp01((toPoint.y * radius / length + centre.y) / b);
                t /= Mathf.Max(t.magnitude, 1e-6f);
            }
            return new Vector2(a * t.x * (point.x < 0f ? -1f : 1f), b * t.y * (point.y < 0f ? -1f : 1f));
        }
    }
}
