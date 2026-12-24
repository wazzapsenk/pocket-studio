using UnityEngine;

namespace Game.Gameplay
{
    [CreateAssetMenu(menuName = "Light Shy/Ship Tuning")]
    public sealed class ShipTuning : ScriptableObject
    {
        [Tooltip("The last safe point is this far before the rock.")]
        [Min(0)] public float lastSafeDistance = 1f;
        [Min(0.1f)] public float rescuedSpeed = 1.5f;
        [Tooltip("How far to the side a rescued ship passes its rock.")]
        [Min(0)] public float detourWidth = 1.2f;
    }
}
