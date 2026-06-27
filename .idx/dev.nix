{ pkgs, ... }: {
  # Use the stable channel for nix packages
  channel = "stable-23.11";

  # List the packages to make available in the environment
  packages = [
    pkgs.python310
    pkgs.python310Packages.pip
    # Add the ollama package from nixpkgs
    pkgs.ollama
  ];

  # Set environment variables
  env = {
    # Add the 'src' directory to the PYTHONPATH
    # This allows you to run your app from the root directory
    # and use imports like 'from gui.main_window import MainWindow'
    PYTHONPATH = "${projectRoot}/src";
  };

  # Project IDX specific configuration
  idx = {
    # List of extensions to install in the editor
    extensions = [
      "ms-python.python",
      "ms-python.vscode-pylance",
    ];

    # Workspace lifecycle hooks
    workspace = {
      # Commands to run when the workspace is first created
      onCreate = {
        install-deps = "pip install -r requirements.txt";
        # Pull the required models. This will be done only once.
        # The downloaded models will persist in your workspace storage.
        setup-ollama = ''
          echo "Pulling Ollama models. This may take several minutes..."
          ollama pull mistral:7b
          ollama pull phi3:mini
          echo "Model downloads complete."
        '';
      };

      # Commands to run every time the workspace starts
      onStart = {
        # Start the Ollama service in the background
        # The '&' is crucial to prevent this from blocking the terminal
        start-ollama = "ollama serve &";
      };
    };

    # Previews are not configured here because Tkinter GUI applications
    # require a graphical display, which is not supported by the default
    # web preview. See the answer below for how to test your GUI.
    previews = {
      enable = false;
    };
  };
}
