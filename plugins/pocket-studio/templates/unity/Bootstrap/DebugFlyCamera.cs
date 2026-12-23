using UnityEngine;
using UnityEngine.InputSystem;

namespace Game.Core
{
    /// <summary>
    /// Free-fly debug camera so the test level can be walked on day one: hold right mouse to look,
    /// WASD to move, Q/E down/up, Shift to go fast. Replace it with the real controller later.
    /// </summary>
    public sealed class DebugFlyCamera : MonoBehaviour
    {
        [SerializeField] private float _speed = 8f;
        [SerializeField] private float _fastMultiplier = 4f;
        [SerializeField] private float _lookSensitivity = 0.15f;

        private float _yaw;
        private float _pitch;

        private void OnEnable()
        {
            var euler = transform.eulerAngles;
            _yaw = euler.y;
            _pitch = euler.x > 180f ? euler.x - 360f : euler.x;
        }

        private void Update()
        {
            var keyboard = Keyboard.current;
            var mouse = Mouse.current;
            if (keyboard == null || mouse == null) return;

            if (mouse.rightButton.isPressed)
            {
                var delta = mouse.delta.ReadValue() * _lookSensitivity;
                _yaw += delta.x;
                _pitch = Mathf.Clamp(_pitch - delta.y, -89f, 89f);
                transform.rotation = Quaternion.Euler(_pitch, _yaw, 0f);
            }

            var planar = new Vector3(Axis(keyboard.dKey, keyboard.aKey), 0f, Axis(keyboard.wKey, keyboard.sKey));
            var move = transform.rotation * planar + Vector3.up * Axis(keyboard.eKey, keyboard.qKey);
            var speed = _speed * (keyboard.leftShiftKey.isPressed ? _fastMultiplier : 1f);
            transform.position += Vector3.ClampMagnitude(move, 1f) * (speed * Time.unscaledDeltaTime);
        }

        private static float Axis(UnityEngine.InputSystem.Controls.KeyControl positive, UnityEngine.InputSystem.Controls.KeyControl negative) =>
            (positive.isPressed ? 1f : 0f) - (negative.isPressed ? 1f : 0f);
    }
}
