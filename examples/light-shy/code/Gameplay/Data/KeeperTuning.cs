using UnityEngine;

namespace Game.Gameplay
{
    [CreateAssetMenu(menuName = "Light Shy/Keeper Tuning")]
    public sealed class KeeperTuning : ScriptableObject
    {
        [Min(0)] public float runSpeed = 5f;
        [Min(0)] public float creepSpeed = 1.5f;
        [Min(0)] public float shoreMargin = 0.3f;
        [Min(0)] public float bodyRadius = 0.3f;

        [Header("Gamepad stick, 0 to 1")]
        [Range(0, 1)] public float stickCreepThreshold = 0.2f;
        [Range(0, 1)] public float stickRunThreshold = 0.6f;
    }
}
