using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>How the light behaves (DESIGN.md 4.3). World units, seconds and degrees.</summary>
    [CreateAssetMenu(menuName = "Light Shy/Light Tuning")]
    public sealed class LightTuning : ScriptableObject
    {
        [Header("Rule 1: running at it")]
        [Min(0)] public float runScareRadius = 3.5f;
        [Min(0)] public float runBoltDistance = 5f;
        [Min(0.1f)] public float runBoltSpeed = 9f;

        [Header("Rule 1: creeping at it")]
        [Min(0)] public float creepScareRadius = 1.75f;
        [Min(0)] public float creepBoltDistance = 1.5f;
        [Min(0.1f)] public float creepBoltSpeed = 4f;

        [Tooltip("Moving within this many degrees of the straight line to the light counts as 'toward' it.")]
        [Range(0, 180)] public float approachAngle = 60f;

        [Header("Moods")]
        [Tooltip("After a bolt, seconds in which it can't be scared again.")]
        [Min(0)] public float rescareDelay = 0.4f;
        [Min(0)] public float waryTime = 2.5f;

        [Header("Rule 5: cornered")]
        [Tooltip("A scare that would move it less than this means it is cornered.")]
        [Min(0)] public float corneredMoveLimit = 1f;

        [Header("Rule 6: it comes back")]
        [Min(0)] public float stillTime = 1f;
        [Min(0)] public float returnSpeed = 2f;
        [Min(0)] public float returnStopDistance = 2.5f;

        [Header("Body")]
        [Min(0)] public float shoreMargin = 0.6f;
        [Min(0)] public float bodyRadius = 0.4f;
    }
}
