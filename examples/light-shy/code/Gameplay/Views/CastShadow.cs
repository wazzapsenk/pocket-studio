using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>A soft shadow on the ground that stretches away from the runaway light, longer and darker when it is near.</summary>
    public sealed class CastShadow : MonoBehaviour
    {
        [SerializeField] private Transform _flame;
        [Tooltip("Pivot at its near end, drawn along its own right.")]
        [SerializeField] private SpriteRenderer _shadow;
        [SerializeField, Min(0.1f)] private float _reach = 5.5f;
        [SerializeField, Min(0)] private float _length = 1.5f;
        [SerializeField, Min(0)] private float _width = 0.7f;
        [SerializeField, Range(0, 1)] private float _alpha = 0.6f;
        [Tooltip("The ground is seen at a slant, so shadows going up or down look shorter.")]
        [SerializeField, Range(0.1f, 1)] private float _slant = 0.6f;

        private void LateUpdate()
        {
            Vector2 away = transform.position - _flame.position;
            var near = Mathf.Clamp01(1f - away.magnitude / _reach);
            _shadow.enabled = near > 0f && away.sqrMagnitude > 0.0001f;
            if (!_shadow.enabled) return;
            var direction = away.normalized;
            direction.y *= _slant;
            var length = _length * (0.55f + near * 0.45f) * direction.magnitude;
            _shadow.transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Atan2(direction.y, direction.x) * Mathf.Rad2Deg);
            _shadow.transform.localScale = new Vector3(length, _width * Mathf.Lerp(1f, _slant, Mathf.Abs(direction.x)), 1f);
            var color = _shadow.color;
            color.a = _alpha * Mathf.SmoothStep(0f, 1f, near * 1.6f);
            _shadow.color = color;
        }
    }
}
