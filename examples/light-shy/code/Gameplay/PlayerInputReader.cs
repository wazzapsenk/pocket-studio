using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Game.Gameplay
{
    /// <summary>Turns the "Keeper" input actions into commands. Bindings live in the LightShyControls asset.</summary>
    public sealed class PlayerInputReader : MonoBehaviour
    {
        [SerializeField] private InputActionAsset _controls;

        private InputActionMap _map;
        private InputAction _moveKeys;
        private InputAction _moveStick;
        private InputAction _creep;
        private InputAction _restart;
        private InputAction _confirm;
        private InputAction _practice;
        private InputAction _pause;

        /// <summary>True when the last thing touched was a gamepad.</summary>
        public bool UsingGamepad { get; private set; }

        public bool RestartPressed => _restart.WasPressedThisFrame();
        public bool ConfirmPressed => _confirm.WasPressedThisFrame();
        public bool PracticePressed => _practice.WasPressedThisFrame();
        public bool PausePressed => _pause.WasPressedThisFrame();

        private void Awake()
        {
            _map = _controls.FindActionMap("Keeper", true);
            _moveKeys = _map.FindAction("MoveKeys", true);
            _moveStick = _map.FindAction("MoveStick", true);
            _creep = _map.FindAction("Creep", true);
            _restart = _map.FindAction("Restart", true);
            _confirm = _map.FindAction("Confirm", true);
            _practice = _map.FindAction("Practice", true);
            _pause = _map.FindAction("Pause", true);
        }

        private void OnEnable() => _map.Enable();
        private void OnDisable() => _map.Disable();

        public KeeperCommand ReadCommand(KeeperTuning tuning)
        {
            var keys = _moveKeys.ReadValue<Vector2>();
            var gamepad = Gamepad.current;
            var keyboard = Keyboard.current;
            if (keyboard != null && keyboard.anyKey.isPressed) UsingGamepad = false;
            else if (gamepad != null && (gamepad.leftStick.ReadUnprocessedValue().magnitude > tuning.stickCreepThreshold ||
                                         gamepad.buttonSouth.isPressed || gamepad.buttonNorth.isPressed || gamepad.startButton.isPressed)) UsingGamepad = true;
            return keys.sqrMagnitude > 0.01f
                ? KeeperCommand.FromKeys(keys, _creep.IsPressed())
                : KeeperCommand.FromStick(ReadRawStick(), tuning);
        }

        // Raw, because the built-in dead zone rescales the stick and would move the creep and run thresholds.
        private Vector2 ReadRawStick()
        {
            var strongest = Vector2.zero;
            var controls = _moveStick.controls;
            for (var i = 0; i < controls.Count; i++)
            {
                if (controls[i] is not Vector2Control stick) continue;
                var value = stick.ReadUnprocessedValue();
                if (value.sqrMagnitude > strongest.sqrMagnitude) strongest = value;
            }
            return strongest;
        }
    }
}
