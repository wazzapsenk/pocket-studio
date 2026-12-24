using UnityEngine;

namespace Game.Gameplay
{
    [CreateAssetMenu(menuName = "Light Shy/Beam Tuning")]
    public sealed class BeamTuning : ScriptableObject
    {
        [Min(0)] public float length = 7.5f;
        [Tooltip("Degrees to each side of the beam's centre.")]
        [Range(0, 90)] public float halfAngle = 20f;
        [Tooltip("Total seconds a rock must be lit before its ship is saved.")]
        [Min(0)] public float litSecondsNeeded = 1.5f;
    }
}
