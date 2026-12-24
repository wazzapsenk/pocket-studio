using UnityEngine;

namespace Game.Gameplay
{
    /// <summary>Placeholder sounds.</summary>
    public sealed class NightAudio : MonoBehaviour
    {
        [SerializeField] private NightRunner _runner;
        [SerializeField] private AudioSource _source;
        [SerializeField] private AudioClip _squeak;
        [SerializeField] private AudioClip _corneredSqueak;
        [SerializeField] private AudioClip _horn;
        [SerializeField] private AudioClip _crunch;
        [SerializeField] private AudioClip _moo;
        [SerializeField, Range(0, 1)] private float _creepSqueakVolume = 0.5f;
        [SerializeField, Range(0, 1)] private float _arrivalHornVolume = 0.35f;

        private void Awake() => _runner.NightStarted += OnNightStarted;
        private void OnDestroy() => _runner.NightStarted -= OnNightStarted;

        private void OnNightStarted(NightSim sim)
        {
            sim.Scared += (plan, gait) => _source.PlayOneShot(
                plan.Cornered || plan.SlipsPast ? _corneredSqueak : _squeak, gait == Gait.Creep ? _creepSqueakVolume : 1f);
            sim.ShipAppeared += _ => _source.PlayOneShot(_horn, _arrivalHornVolume);
            sim.ShipRescued += _ => _source.PlayOneShot(_horn);
            sim.ShipWrecked += _ => _source.PlayOneShot(_crunch);
            sim.CowLit += () => _source.PlayOneShot(_moo);
        }
    }
}
