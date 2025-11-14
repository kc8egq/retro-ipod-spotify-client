# view_interface.py
import abc
from typing import Any, Dict
from pydantic import BaseModel
from typing import Optional, Union
from Model.domain_objects import GetPlaybackState

class ISpotifyView(abc.ABC):
    """Abstract Base Class (Interface) for the Spotify View."""

    @abc.abstractmethod
    def display_playback_state(self, playback_info: GetPlaybackState):
        """
        Presents the retrieved playback state data in the UI using the Pydantic model.
        """
        pass
    