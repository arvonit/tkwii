from torch import nn
import torch


class MarioKartWiiModel(nn.Module):
    """
    An implementation of NVIDIA's End to End Learning for Self-Driving Car.
    """

    def __init__(
        self,
        input_shape=(3, 66, 200),  # Image is 200x66 and 3 channels for RGB
        output_shape=4,  # Left stick X, A, drift, and D-pad up
        drop_rate=0.2,
    ):
        super().__init__()
        channels = input_shape[0]

        self.conv_layer = nn.Sequential(
            nn.Conv2d(channels, 24, 5, stride=2),
            nn.ReLU(),
            nn.Conv2d(24, 36, kernel_size=5, stride=2),
            nn.ReLU(),
            nn.Conv2d(36, 48, kernel_size=5, stride=2),
            nn.ReLU(),
            nn.Conv2d(48, 64, kernel_size=3),
            nn.ReLU(),
            nn.Conv2d(64, 64, kernel_size=3),
            nn.ReLU(),
            nn.Flatten(),
        )

        # Run one blank test image through the convolutional layers to count how many
        # features they output since the next layer needs to know that count in advance
        with torch.no_grad():
            flat_size = self.conv_layer(torch.zeros(1, *input_shape)).shape[1]

        self.head = nn.Sequential(
            nn.Linear(flat_size, 1164),
            nn.ReLU(),
            nn.Dropout(drop_rate),
            nn.Linear(1164, 100),
            nn.ReLU(),
            nn.Dropout(drop_rate),
            nn.Linear(100, 50),
            nn.ReLU(),
            nn.Dropout(drop_rate),
            nn.Linear(50, 10),
            nn.ReLU(),
            nn.Dropout(drop_rate),
            nn.Linear(10, output_shape),
            # nn.Softsign(),
        )

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """
        Predicts the steering (-1 to 1) and the button logits (A, drift, D-pad up) for
        a batch of images.
        """
        out = self.head(self.conv_layer(x))
        # Use tanh to keep steering range between -1 and 1
        steering = torch.tanh(out[:, :1])
        button_logits = out[:, 1:]
        return steering, button_logits
