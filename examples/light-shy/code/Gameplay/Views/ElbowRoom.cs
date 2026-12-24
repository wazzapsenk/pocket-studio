using System;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>
    /// Nudges a picture aside when the light stands on the same spot, so both faces stay visible.
    /// Only the picture moves; the rules still use the real position.
    /// </summary>
    [Serializable]
    public struct ElbowRoom
    {
        [SerializeField, Min(0.01f)] private float _distance;
        [SerializeField, Min(0)] private float _speed;

        private Vector2 _offset;

        public ElbowRoom(float distance, float speed)
        {
            _distance = distance;
            _speed = speed;
            _offset = Vector2.zero;
        }

        public Vector2 Step(Vector2 self, Vector2 light, float dt)
        {
            // Drawn wider than tall, so stepping sideways and up clears the face best.
            var apart = self - light;
            var gap = apart.magnitude;
            var side = new Vector2(apart.x < 0f ? -1f : 1f, 0.35f).normalized;
            var target = gap < _distance ? side * (_distance - gap) : Vector2.zero;
            _offset = Vector2.MoveTowards(_offset, target, _speed * dt);
            return _offset;
        }
    }
}
