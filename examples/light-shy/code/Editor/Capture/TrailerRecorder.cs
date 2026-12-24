using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Game.Gameplay;
using UnityEditor;
using UnityEditor.Recorder;
using UnityEditor.Recorder.Encoder;
using UnityEditor.Recorder.Input;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace Game.EditorTools.Capture
{
    /// <summary>
    /// Records the trailer takes with Unity Recorder: 1920x1080, 60 fps, H.264, no sound. Menu: Light Shy > Trailer.
    /// Each take is rehearsed first without pictures, to find its exact moment; then the same night is really played.
    /// Nothing is saved into the scene: the close camera and the hidden controls only exist while playing.
    /// </summary>
    [InitializeOnLoad]
    public static class TrailerRecorder
    {
        public const string Folder = "Docs/Trailer/takes";
        private const string CloseSuffix = "_close";
        private const string ScenePath = "Assets/_Game/_Levels/Night01.unity";
        private const string QueueKey = "LightShy.TrailerQueue";
        private const float SettleSeconds = 8f; // longer than a finished ship stays on screen
        private const float LongestNight = 400f;

        private static NightRunner _runner;
        private static RecorderController _recorder;
        private static CloseCamera _closeCamera;
        private static readonly List<Renderer> HiddenClouds = new List<Renderer>();
        private static string _current;
        private static float _startAt;
        private static float _stopAt;

        static TrailerRecorder() => EditorApplication.update += Update;

        public static bool IsBusy => Queue.Length > 0 || _current != null;

        private static string[] Queue
        {
            get => SessionState.GetString(QueueKey, "").Split(new[] { ',' }, StringSplitOptions.RemoveEmptyEntries);
            set => SessionState.SetString(QueueKey, string.Join(",", value));
        }

        [MenuItem("Light Shy/Trailer/Record all takes")]
        public static void RecordAll() =>
            Record(TrailerTakes.All.SelectMany(t => t.HasCloseVersion ? new[] { t.Name, t.Name + CloseSuffix } : new[] { t.Name }).ToArray());

        [MenuItem("Light Shy/Trailer/Rehearse (timings in the Console)")]
        public static void RehearseAll()
        {
            var data = Object.FindAnyObjectByType<NightRunner>().Data;
            foreach (var take in TrailerTakes.All) Debug.Log(Describe(take, data));
        }

        /// <summary>Records the named takes; add "_close" to a name for its close version.</summary>
        public static void Record(params string[] names)
        {
            if (IsBusy) throw new InvalidOperationException("Already recording.");
            if (!EditorApplication.isPlaying)
            {
                if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
                if (SceneManager.GetActiveScene().path != ScenePath) EditorSceneManager.OpenScene(ScenePath);
            }
            Queue = names;
            EditorApplication.isPlaying = true;
        }

        public static string Describe(TrailerTake take, NightData data)
        {
            var (from, to, sim) = Rehearse(take, data);
            return $"{take.Name}: {from:0.00} to {to:0.00} = {to - from:0.0} s; home {sim.ShipsHome}, wrecks {sim.Wrecks}, {sim.Outcome}";
        }

        private static (float from, float to, NightSim sim) Rehearse(TrailerTake take, NightData data)
        {
            var sim = new NightSim(data, false);
            var play = take.Player(data);
            var from = float.NaN;
            while (sim.Time < LongestNight)
            {
                sim.Step(Time.fixedDeltaTime, play(sim));
                if (float.IsNaN(from) && take.From(sim)) from = sim.Time - take.Lead;
                if (!float.IsNaN(from) && take.Until(sim)) return (from, sim.Time + take.Tail, sim);
                if (sim.Outcome != NightOutcome.Playing) break;
            }
            throw new InvalidOperationException($"{take.Name}: its moment never came ({sim.Outcome} at {sim.Time:0.0} s, from {from}).");
        }

        private static void Update()
        {
            if (!EditorApplication.isPlaying)
            {
                _current = null;
                return;
            }
            if (_current == null)
            {
                if (Queue.Length > 0 && Time.frameCount > 3) Prepare(Queue[0]);
                return;
            }

            if (_runner.Paused) _runner.SetPaused(false); // the game pauses itself when the Editor loses focus
            if (_recorder == null)
            {
                if (Time.time >= _startAt) StartRecording();
                return;
            }
            if (Time.time >= _stopAt) Finish();
        }

        private static void Prepare(string name)
        {
            try
            {
                var close = name.EndsWith(CloseSuffix, StringComparison.Ordinal);
                var take = TrailerTakes.Find(close ? name.Substring(0, name.Length - CloseSuffix.Length) : name);
                _runner = Object.FindAnyObjectByType<NightRunner>();
                Application.runInBackground = true;
                AudioListener.volume = 0f;
                GameObject.Find("Hud").transform.Find("ControlsPanel").gameObject.SetActive(false);

                var (from, to, _) = Rehearse(take, _runner.Data);
                var play = take.Player(_runner.Data);
                _runner.CommandSource = play;
                _runner.Begin(false);
                // Nobody needs to watch the part before: step through it, then let the picture settle.
                while (_runner.Sim.Time < from - SettleSeconds) _runner.Sim.Step(Time.fixedDeltaTime, play(_runner.Sim));

                _startAt = Time.time + Mathf.Max(0f, from - _runner.Sim.Time);
                _stopAt = _startAt + (to - from);
                _closeCamera = close ? new CloseCamera(_runner, take.AlsoShow) : null;
                if (take.ClearSkyAt.HasValue) HideClouds(take.ClearSkyAt.Value);
                _current = name;
            }
            catch (Exception)
            {
                Queue = Array.Empty<string>();
                throw;
            }
        }

        private static void HideClouds(Vector2 place)
        {
            foreach (var cloud in Object.FindAnyObjectByType<CloudsView>().GetComponentsInChildren<Renderer>())
            {
                if (Mathf.Abs(cloud.transform.position.y - place.y) > 5f || Mathf.Abs(cloud.transform.position.x - place.x) > 13f) continue;
                cloud.enabled = false;
                HiddenClouds.Add(cloud);
            }
        }

        private static void StartRecording()
        {
            Directory.CreateDirectory(Folder);
            var movie = ScriptableObject.CreateInstance<MovieRecorderSettings>();
            movie.name = _current;
            movie.Enabled = true;
            movie.EncoderSettings = new CoreEncoderSettings
            {
                Codec = CoreEncoderSettings.OutputCodec.MP4,
                EncodingQuality = CoreEncoderSettings.VideoEncodingQuality.High,
            };
            movie.ImageInputSettings = new GameViewInputSettings { OutputWidth = 1920, OutputHeight = 1080 };
            movie.CaptureAudio = false;
            movie.OutputFile = Path.GetFullPath(Path.Combine(Folder, _current));

            var settings = ScriptableObject.CreateInstance<RecorderControllerSettings>();
            settings.AddRecorderSettings(movie);
            settings.SetRecordModeToManual();
            settings.FrameRate = 60f;
            settings.CapFrameRate = false;
            _recorder = new RecorderController(settings);
            _recorder.PrepareRecording();
            if (!_recorder.StartRecording()) Debug.LogError($"Recorder did not start for {_current}.");
        }

        private static void Finish()
        {
            _recorder.StopRecording();
            _recorder = null;
            _closeCamera?.Dispose();
            _closeCamera = null;
            foreach (var cloud in HiddenClouds) if (cloud != null) cloud.enabled = true;
            HiddenClouds.Clear();
            Debug.Log($"Recorded {_current}");
            _current = null;
            Queue = Queue.Skip(1).ToArray();
            if (Queue.Length > 0) return;
            AudioListener.volume = 1f;
            EditorApplication.isPlaying = false;
        }

        /// <summary>A second camera that exists only during a close take and follows the light smoothly.</summary>
        private sealed class CloseCamera : IDisposable
        {
            private const float HalfHeight = 4.3f;
            private const float SmoothSeconds = 0.38f;
            private const float LookAhead = 2.2f;
            private const float LongestPan = 5.2f; // further, and the light would leave the picture

            private readonly NightRunner _runner;
            private readonly Func<NightSim, Vector2?> _alsoShow;
            private readonly Transform _light;
            private readonly Camera _gameCamera;
            private readonly Camera _camera;
            private Vector2 _place;
            private Vector2 _speed;

            public CloseCamera(NightRunner runner, Func<NightSim, Vector2?> alsoShow)
            {
                _runner = runner;
                _alsoShow = alsoShow;
                _light = Object.FindAnyObjectByType<LightView>().transform;
                _gameCamera = Camera.main;
                var holder = new GameObject("Trailer close camera") { hideFlags = HideFlags.DontSave };
                _camera = holder.AddComponent<Camera>();
                _camera.CopyFrom(_gameCamera);
                _camera.orthographicSize = HalfHeight;
                _camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;
                _gameCamera.enabled = false;
                _place = Target();
                Application.onBeforeRender += Follow;
            }

            public void Dispose()
            {
                Application.onBeforeRender -= Follow;
                if (_gameCamera != null) _gameCamera.enabled = true;
                if (_camera != null) Object.Destroy(_camera.gameObject);
            }

            private void Follow()
            {
                if (_camera == null) return;
                if (Time.deltaTime > 0f) _place = Vector2.SmoothDamp(_place, Target(), ref _speed, SmoothSeconds, float.MaxValue, Time.deltaTime);
                _camera.transform.position = new Vector3(_place.x, _place.y, -10f);
            }

            // Looks a little where the beam points, and never past the edge of the painted world.
            private Vector2 Target()
            {
                var light = _runner.Sim.Light;
                var target = (Vector2)_light.position + (light.BeamOn ? light.Direction * LookAhead : Vector2.zero);
                var other = _alsoShow?.Invoke(_runner.Sim);
                if (other.HasValue) target = (Vector2)_light.position + Vector2.ClampMagnitude(other.Value - (Vector2)_light.position, LongestPan);
                var room = _runner.Data.island.viewSize * 0.5f - new Vector2(HalfHeight * _camera.aspect, HalfHeight);
                return new Vector2(Mathf.Clamp(target.x, -room.x, room.x), Mathf.Clamp(target.y, -room.y, room.y));
            }
        }
    }
}
