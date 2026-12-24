using UnityEngine;
using UnityEngine.SceneManagement;

namespace Game.Core
{
    /// <summary>
    /// Entry point in the persistent Bootstrap scene. Create game-wide services here, then the first scene loads additively.
    /// </summary>
    public sealed class GameBootstrap : MonoBehaviour
    {
        [Tooltip("Scene to open first. Night01 while there are no menus (v0.1); MainMenu later.")]
        [SerializeField] private string _firstScene = "Night01";

        private void Start()
        {
            if (SceneManager.GetSceneByName(_firstScene).isLoaded) return; // already open in the Editor
            var load = SceneManager.LoadSceneAsync(_firstScene, LoadSceneMode.Additive);
            load.completed += _ => SceneManager.SetActiveScene(SceneManager.GetSceneByName(_firstScene));
        }
    }
}
