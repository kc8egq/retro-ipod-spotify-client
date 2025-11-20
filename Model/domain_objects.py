from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Any, Dict, List, Literal, Optional, Union
from Constants.constants import NOW_PLAYING_RENDER
import json
from typing import Dict, Any, List, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, RootModel

class UserDevice():
    __slots__ = ['id', 'is_active', 'is_private_session','is_restricted','name','type','volume_percent','supports_volume']
    def __init__(self, id, is_active, is_private_session,is_restricted,name,type,volume_percent,supports_volume):
        self.id = id
        self.is_active = is_active
        self.is_private_session = is_private_session
        self.is_restricted = is_restricted
        self.name = name
        self.type = type
        self.volume_percent = volume_percent
        self.supports_volume = supports_volume
        self.supports_volume = supports_volume

class UserTrack():
    __slots__ = ['title', 'artist', 'album', 'uri']
    def __init__(self, title, artist, album, uri):
        self.title = title
        self.artist = artist
        self.album = album
        self.uri = uri
    def __str__(self):
        return self.title + " - " + self.artist + " - " + self.album

class UserEpisode():
    __slots__ = ['name', 'publisher', 'show', 'uri']
    def __init__(self, name, publisher, show, uri):
        self.name = name
        self.publisher = publisher
        self.show = show
        self.uri = uri
    def __str__(self):
        return self.name + " - " + self.publisher

class UserShow():
    __slots__ = ['name', 'publisher', 'episode_count', 'uri']
    def __init__(self, name, publisher, episode_count, uri):
        self.name = name
        self.publisher = publisher
        self.episode_count = episode_count
        self.uri = uri
    def __str__(self):
        return self.name + " - " + self.publisher

class SearchResults():
    __slots__ = ['tracks', 'artists', 'albums', 'album_track_map']
    def __init__(self, tracks, artists, albums, album_track_map):
        self.tracks = tracks
        self.artists = artists
        self.albums = albums
        self.album_track_map = album_track_map        
        
class UserPlaylist(): 
    __slots__ = ['name', 'idx', 'uri', 'track_count']
    def __init__(self, name, idx, uri, track_count):
        self.name = name
        self.idx = idx
        self.uri = uri
        self.track_count = track_count

    def __str__(self):
        return self.name

class CopyRights(BaseModel):
    "array of Copyright Object"
    text: str
    type: str
    
class Restrictions(BaseModel):
    reson: str   

class Followers(BaseModel):
    href: Optional[str]=None
    total: int

class ExternalIds(BaseModel):
    """Models the Spotify API ExternalIds object."""
    isrc: Optional[str] = Field(None, description="International Standard Recording Code")
    ean: Optional[str] = Field(None, description="International Article Number")
    upc: Optional[str] = Field(None, description="Universal Product Code")   

class Cursors(BaseModel):
    after: Optional[str]
    before: Optional[str] = None
            
class ExternalUrls(BaseModel):
    """Models the Spotify API ExternalUrls object."""
    spotify: str
            
class Images(BaseModel):
    url: str
    height: Optional[int]=None
    width: Optional[int]=None
    
class Disallows(BaseModel):
    """Models the Spotify API Disallows object within actions."""
    interrupting_playback: Optional[bool] = None
    pausing: Optional[bool] = None
    resuming: Optional[bool] = None
    seeking: Optional[bool] = None
    skipping_next: Optional[bool] = None
    skipping_prev: Optional[bool] = None
    toggling_repeat_context: Optional[bool] = None
    toggling_shuffle: Optional[bool] = None
    toggling_repeat_track: Optional[bool] = None
    transferring_playback: Optional[bool] = None
    
class Actions(BaseModel):
    """Models the Spotify API Actions object."""
    disallows: Disallows = Field(default_factory=Disallows) # Use default_factory for mutable defaults   

class Artist(BaseModel):
    """An Artist"""
    external_urls: dict[str,str]
    followers: Optional[Followers] = None
    genres: Optional[List[str]] = Field(default_factory=list)
    href: HttpUrl
    id: str
    images: Optional[List[Images]] = None
    name: str
    popularity: Optional[int] = None
    type: str
    uri: str    
    
class Artists(BaseModel):
    """array of SimplifiedArtistObject"""
    href: str
    limit: int
    next: Optional[str]
    cursors: Cursors
    total: int
    items: List[Artist]

class LinkFrom(BaseModel):
    external_urls: dict[str,str]
    href:str
    id:str
    type:str
    uri:str
    
class Items(BaseModel):
    artists: Artist
    available_markets: List[str] 
    disc_number: int
    duration_ms: int    
    explicit: bool
    external_urls: dict[str,str]
    href: str
    id: str
    is_playable: bool
    linked_from: LinkFrom
    restrictions: Restrictions
    name:str
    preview_url:str
     
class Album(BaseModel):
    """Models the Album object within the Track structure."""
    album_type: str
    total_tracks: int
    available_markets: Optional[List[str]] = None 
    external_urls: dict[str,str]   
    href: str
    id: str
    images: List[Images]
    name: str
    release_date: str
    release_date_precision: str
    restrictions: Optional[Restrictions] = None
    artists: List[Artist]
    #tracks: Optional[Tracks] = None
    copyrights: Optional[List[CopyRights]] = None
    external_ids: Optional[ExternalIds] = None
    label: Optional[str] = None
    popularity: Optional[int] = None

    type: str
    uri: str
    genres: List[str] = Field(
        default_factory=list,
        description="Deprecated: The array is always empty.",
        json_schema_extra={"deprecated": True}
    )

class Tracks(BaseModel):
    album: Album
    artists: Artists
    available_markets: List[str]
    disc_number: int
    duration_ms: int
    explicit: bool
    external_ids: ExternalIds
    external_urls: ExternalUrls
    href: str
    id: str
    is_playable: bool
    linked_from: LinkFrom
    restrictions: Restrictions
    name:str
    popularity: int
    preview_url:str
    track_number: int
    type: str
    uri: str
    is_local: bool
    
class Context(BaseModel):
        type: Optional[str] = None
        href: Optional[str] = None
        url: Optional[str] = None
        external_urls: dict[str,str]
  
class Track(BaseModel):
    """
    Models the main Spotify API Track object provided in the schema.
    """
    album: Optional[Album] = None
    artists: Optional[List[Artist]] = None
    available_markets: Optional[List[str]] = None
    disc_number: Optional[int] = None
    duration_ms:int
    explicit:bool
    external_ids: Optional[ExternalIds] = None
    external_urls: Optional[dict[str, str]] = None
    href:str
    id:str
    is_playable: Optional[bool] = None
    linked_from: Optional[dict] = None
    restrictions: Optional[Restrictions] = None    

    name:str
    popularity: Optional[int] = None
    preview_url:Optional[str]=None
    track_number: Optional[int] = None
    type:str
    uri:str
    is_local: Optional[bool] = None
    type: Literal['track'] = 'track'
    
class Show(BaseModel):
    available_markets: List[str]
    copyrights: List[CopyRights]
    description:str
    html_description:str
    explicit:bool
    external_urls:dict[str,str]
    href:str
    id:str
    images: List[Images]
    is_externally_hosted:bool
    languages:List[str]
    media_type:str
    name:str
    publisher:str
    type:str
    uri:str
    total_episodes:int

    
class Episode(BaseModel):
    """
    Placeholder for a Spotify API Episode object. 
    Define its __slots__ and __init__ here when you have the data structure.
    """
    audio_preview_url: Optional[str] = None
    description: Optional[str] = None
    html_description: Optional[str] = None
    duration_ms:int
    explicit:bool
    external_urls:dict[str,str]
    href:str
    id:str
    images: Optional[List[Images]] = None 
    is_externally_hosted: Optional[bool] = None
    is_playable: Optional[bool] = None
    language: Optional[str] = None
    languages: Optional[List[str]] = None
    name:str
    release_date:str
    release_date: Optional[str] = None
    release_date_precision: Optional[str] = None
    type:str
    uri:str
    restrictions: Optional[Restrictions] = None
    show: Optional[Show] = None
    type: Literal['episode'] = 'episode'

class Device(BaseModel):
    id:str
    is_active:bool
    is_private_session:bool
    is_restricted:bool
    name:str
    type:str
    volume_percent: int
    supports_volume:bool
#currently playing back    
class GetPlaybackState(BaseModel):
    device:Device
    repeat_state:str
    shuffle_state:bool
    context: Optional[Context] = None
    timestamp:int
    progress_ms:int
    is_playing: bool
    #item: Track | Episode | None = None
    item: Optional[Union[Track, Episode]] = Field(None, discriminator='type')
    currently_playing_type:str
    actions:Actions
    
class TopTracksResponse(BaseModel):
    tracks: List[Track]
#Albums
class SavedAlbumObject(BaseModel):
    added_at: datetime
    album: Album
    
class SavedAlbums(BaseModel):
    href: str
    limit: int
    offset: int
    total: int
    next: Optional[str] = None
    previous: Optional[str] = None
    # This 'items' field is the list you were trying to validate directly before
    items: List[SavedAlbumObject]
    
class AlbumTracks(BaseModel):
    href: str
    limit: int
    next: Optional[str]
    offset: int
    previous: Optional[str]
    total: int
    items: List[Track]

class Owner(BaseModel):
    external_urls: ExternalUrls
    href:str
    id: str
    type: str
    uri: str
    display_name: Optional[str]
#Playlists
class AddedBy(BaseModel):
    external_urls: ExternalUrls
    href: str
    id: str
    type: str
    uri: str
    
class PlaylistTrackObject(BaseModel):
    added_at: str
    #track: Track
    added_by: AddedBy
    is_local: bool
    track: Optional[Union[Track, Episode]] = Field(None, discriminator='type')
      
class PlaylistTracks(BaseModel):
    href: str
    limit: int
    next: Optional[str] = None
    offset: int
    previous: Optional[str] = None
    total: int
    items: List[PlaylistTrackObject] 

class TracksSummary(BaseModel):
    href: HttpUrl
    total: int
        
class PlaylistItems(BaseModel):
    collaborative: bool
    description: str
    external_urls: ExternalUrls
    href: str
    id: str
    images: List[Images]
    name: str
    owner: Owner
    public: bool
    snapshot_id: str
    tracks: Optional[TracksSummary]
    type: str
    uri: str    
            
class CurrentUsersPlaylists(BaseModel):
    href: str
    limit: int
    next: Optional[str]
    offset: int
    previous: Optional[str]
    total: int
    items: List[PlaylistItems]
    
#Podcasts SavedShows
class ResumePoint(BaseModel):
    fully_played: bool
    resume_position_ms: int
    
class SimplifiedEpisodeObject(BaseModel):
    audio_preview_url: Optional[str] = None
    description: str
    html_description: str
    duration_ms: int
    explicit: bool
    external_urls: ExternalUrls
    href: str
    id: str
    images: List[Images]
    is_externally_hosted: bool
    is_playable: bool
    language: Annotated[str, Field(deprecated=True)]
    name: str
    release_date: str
    release_date_precision: str
    resume_point: Optional[ResumePoint] = None 
    type: str
    uri: str
    restrictions: Optional[Restrictions] = None 
#        
class ShowEpisodes(BaseModel):
    href: str
    limit: int
    next: Optional[str] = None
    offset: int
    previous: Optional[str] = None
    total: int
    items: List[SimplifiedEpisodeObject]

class SavedShowObject(BaseModel):
    added_at: str
    show: Show
#            
class UserSavedShows(BaseModel):
    href: str
    limit: int
    next: Optional[str] = None
    offset: int
    previous: Optional[str] = None
    total: int
    items: List[SavedShowObject]