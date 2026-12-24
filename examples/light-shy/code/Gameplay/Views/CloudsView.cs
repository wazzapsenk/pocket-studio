using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Slides its children slowly sideways and brings them back on the other side.</summary>
    public sealed class CloudsView : MonoBehaviour
    {
        [SerializeField] private float _speed = 0.22f;
        [Tooltip("Half the distance a cloud travels before it comes back.")]
        [SerializeField, Min(1)] private float _reach = 23f;

        private void Update()
        {
            for (var i = 0; i < transform.childCount; i++)
            {
                var cloud = transform.GetChild(i);
                var place = cloud.localPosition;
                place.x += _speed * (1f + 0.25f * (i % 3)) * Time.deltaTime;
                if (place.x > _reach) place.x -= _reach * 2f;
                cloud.localPosition = place;
            }
        }
    }
}
