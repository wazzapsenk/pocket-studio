using System;
using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>A damped spring for squash and stretch: kick it, and it wobbles back to zero.</summary>
    [Serializable]
    public struct Springy
    {
        [SerializeField, Min(1)] private float _stiffness;
        [SerializeField, Min(0)] private float _damping;

        private float _speed;

        public Springy(float stiffness, float damping)
        {
            _stiffness = stiffness;
            _damping = damping;
            _speed = 0f;
            Value = 0f;
        }

        public float Value { get; private set; }

        public void Kick(float speed) => _speed += speed;

        public void Rest()
        {
            _speed = 0f;
            Value = 0f;
        }

        public float Step(float dt)
        {
            dt = Mathf.Min(dt, 1f / 30f);
            _speed += (-_stiffness * Value - _damping * _speed) * dt;
            Value = Mathf.Clamp(Value + _speed * dt, -0.5f, 0.5f);
            return Value;
        }

        /// <summary>Taller means thinner, so the volume stays about the same.</summary>
        public static Vector3 Scale(float stretch) => new Vector3(1f - stretch * 0.75f, 1f + stretch, 1f);
    }
}
