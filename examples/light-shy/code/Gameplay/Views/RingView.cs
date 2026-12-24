using UnityEngine;
using UnityEngine.UI;

namespace Game.Gameplay
{
    /// <summary>A golden rope that winds round an iron ring, clockwise from the top.</summary>
    public sealed class RingView : MonoBehaviour
    {
        [Tooltip("Filled image, radial 360.")]
        [SerializeField] private Image _rope;
        [Tooltip("Grows a little as it fills.")]
        [SerializeField, Min(0)] private float _swell = 0.15f;

        public void SetFill(float share)
        {
            share = Mathf.Clamp01(share);
            _rope.fillAmount = share;
            transform.localScale = Vector3.one * (1f + share * _swell);
        }
    }
}
