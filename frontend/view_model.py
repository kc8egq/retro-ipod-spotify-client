import spotify_manager
import re as re
from functools import lru_cache 
import logging
import os
from spotify_manager import UserDevice


logger = logging.getLogger(__name__)

MENU_PAGE_SIZE = 6

# Screen render types
MENU_RENDER_TYPE = 0
NOW_PLAYING_RENDER = 1
SEARCH_RENDER = 2

# Menu line item types
LINE_NORMAL = 0
LINE_HIGHLIGHT = 1
LINE_TITLE = 2
redirect_uri = os.getenv("SPOTIPY_REDIRECT_URI")


logger.info("Attempting to refresh devices. This will start the Spotipy authentication flow.")

try:
    spotify_manager.refresh_data()
    logger.info("Device refresh completed successfully.")
except Exception as e:
    logger.error("An error occurred during device refresh.", exc_info=True)
    logger.info("Spotipy might be trying to start a local server for authentication.")
    logger.info("The redirect URI {redirect_uri} be configured in spotify_manager.py or as an environment variable.")


class LineItem():
    def __init__(self, title = "", line_type = LINE_NORMAL, show_arrow = False):
        self.title = title
        self.line_type = line_type
        self.show_arrow = show_arrow

class Rendering():
    def __init__(self, type):
        self.type = type

    def unsubscribe(self):
        pass

class MenuRendering(Rendering):
    def __init__(self, header = "", lines = [], page_start = 0, total_count = 0):
        super().__init__(MENU_RENDER_TYPE)
        self.lines = lines
        self.header = header
        self.page_start = page_start
        self.total_count = total_count
        self.now_playing = spotify_manager.DATASTORE.now_playing
        self.has_internet = spotify_manager.has_internet

class NowPlayingRendering(Rendering):
    def __init__(self):
        super().__init__(NOW_PLAYING_RENDER)
        self.callback = None
        self.after_id = None

    def subscribe(self, app, callback):
        if callback == self.callback:
            return
        new_callback = self.callback is None
        self.callback = callback
        self.app = app
        if new_callback:
            self.refresh()

    def refresh(self):
        if not self.callback:
            return
        if self.after_id:
            self.app.after_cancel(self.after_id)
        self.callback(spotify_manager.DATASTORE.now_playing)
        self.after_id = self.app.after(500, lambda: self.refresh())

    def unsubscribe(self):
        super().unsubscribe()
        self.callback = None
        self.app = None

class NowPlayingCommand():
    def __init__(self, runnable = lambda:()):
        self.has_run = False
        self.runnable = runnable
    
    def run(self):
        self.has_run = True
        self.runnable()

class SearchRendering(Rendering):
    def __init__(self, query, active_char):
        super().__init__(SEARCH_RENDER)
        self.query = query
        self.active_char = active_char
        self.loading = False
        self.callback = None
        self.results = None

    def get_active_char(self):
        return ' ' if self.active_char == 26 else chr(self.active_char + ord('a'))

    def subscribe(self, app, callback):
        if (callback == self.callback):
            return
        new_callback = self.callback is None
        self.callback = callback
        self.app = app
        if new_callback:
            self.refresh()

    def refresh(self):
        if not self.callback:
            return
        self.callback(self.query, self.get_active_char(), self.loading, self.results)
        self.results = None

    def unsubscribe(self):
        super().unsubscribe()
        self.callback = None
        self.app = None

class SearchPage():
    def __init__(self, previous_page):
        self.header = "Search"
        self.has_sub_page = True
        self.previous_page = previous_page
        self.live_render = SearchRendering("", 0)
        self.is_title = False

    def nav_prev(self):
        self.live_render.query = self.live_render.query[0:-1]
        self.live_render.refresh()

    def nav_next(self):
        if len(self.live_render.query) > 15:
            return
        active_char = ' ' if self.live_render.active_char == 26 \
          else chr(self.live_render.active_char + ord('a')) 
        self.live_render.query += active_char
        self.live_render.refresh()

    def nav_play(self):
        pass

    def nav_up(self):
        self.live_render.active_char += 1
        if (self.live_render.active_char > 26):
            self.live_render.active_char = 0
        self.live_render.refresh()

    def nav_down(self):
        self.live_render.active_char -= 1
        if (self.live_render.active_char < 0):
            self.live_render.active_char = 26
        self.live_render.refresh()

    def run_search(self, query):
        self.live_render.loading = True
        self.live_render.refresh()
        self.live_render.results = spotify_manager.search(query)
        self.live_render.loading = False
        self.live_render.refresh()

    def nav_select(self):
        spotify_manager.run_async(lambda: self.run_search(self.live_render.query))
        return self

    def nav_back(self):
        return self.previous_page

    def render(self):
        return self.live_render

class NowPlayingPage():
    def __init__(self, previous_page, header, command):
        self.has_sub_page = False
        self.previous_page = previous_page
        self.command = command
        self.header = header
        self.live_render = NowPlayingRendering()
        self.is_title = False

    def play_previous(self):
        spotify_manager.play_previous()
        self.live_render.refresh()

    def play_next(self):
        spotify_manager.play_next()
        self.live_render.refresh()

    def toggle_play(self):
        spotify_manager.toggle_play()
        self.live_render.refresh()

    def nav_prev(self):
        spotify_manager.run_async(lambda: self.play_previous()) 

    def nav_next(self):
        spotify_manager.run_async(lambda: self.play_next()) 

    def nav_play(self):
        spotify_manager.run_async(lambda: self.toggle_play()) 

    def nav_up(self):
        pass

    def nav_down(self):
        pass

    def nav_select(self):
        return self

    def nav_back(self):
        return self.previous_page

    def render(self):
        if (not self.command.has_run):
            self.command.run()
        return self.live_render

EMPTY_LINE_ITEM = LineItem()
class MenuPage():
    def __init__(self, header, previous_page, has_sub_page, is_title = False):
        self.index = 0
        self.page_start = 0
        self.header = header
        self.has_sub_page = has_sub_page
        self.previous_page = previous_page
        self.is_title = is_title

    def total_size(self):
        return 0

    def page_at(self, index):
        return None

    def nav_prev(self):
        spotify_manager.run_async(lambda: spotify_manager.play_previous()) 

    def nav_next(self):
        spotify_manager.run_async(lambda: spotify_manager.play_next()) 

    def nav_play(self):
        spotify_manager.run_async(lambda: spotify_manager.toggle_play()) 
    
    def get_index_jump_up(self):
        return 1

    def get_index_jump_down(self):
        return 1

    def nav_up(self):
        jump = self.get_index_jump_up()
        if(self.index >= self.total_size() - jump):
            return
        if (self.index >= self.page_start + MENU_PAGE_SIZE - jump):
            self.page_start = self.page_start + jump
        self.index = self.index + jump

    def nav_down(self):
        jump = self.get_index_jump_down()
        if(self.index <= (jump - 1)):
            return
        if (self.index <= self.page_start + (jump - 1)):
            self.page_start = self.page_start - jump
            if (self.page_start == 1):
                self.page_start = 0
        self.index = self.index - jump

    def nav_select(self):
        return self.page_at(self.index)

    def nav_back(self):
        return self.previous_page

    def render(self):
        lines = []
        total_size = self.total_size()
        logger.info(f"Rendering menu for {self.header}. Total size: {total_size}. Page start: {self.page_start}")
        
        for i in range(self.page_start, self.page_start + MENU_PAGE_SIZE):
            if (i < total_size):
                page = self.page_at(i)
                if (page is None):
                    logger.warning(f"Menu item at index {i} returned None.")
                    lines.append(LineItem("Error", LINE_NORMAL, False)) # Add a placeholder
                else:
                    is_highlighted = (i == self.index)
                    line_item_title = page.header
                    if line_item_title is None:
                        logger.warning(f"Page at index {i} has no header.")
                        line_item_title = "Untitled Page"

                    lines.append(LineItem(
                        line_item_title, 
                        LINE_HIGHLIGHT if is_highlighted else LINE_NORMAL,
                        page.has_sub_page
                    ))
            else:
                lines.append(EMPTY_LINE_ITEM)
        
        return MenuRendering(self.header, lines, self.page_start, total_size)
 
class ErrorPage(MenuPage):
    def __init__(self, message, previous_page):
        super().__init__("Error", previous_page, has_sub_page=False)
        self.message = message

    def get_content(self):
        return [self.message]  
         
class ShowsPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__(self.get_title(), previous_page, has_sub_page=True)
        self.shows = self.get_content()
        self.num_shows = len(self.shows)

    def get_title(self):
        return "Podcasts"
    
    def get_content(self):
        return spotify_manager.DATASTORE.getAllSavedShows()

    def total_size(self):
        return self.num_shows

    @lru_cache(maxsize=15)
    def page_at(self, index):
        return SingleShowPage(self.shows[index], self)

class PlaylistsPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__(self.get_title(), previous_page, has_sub_page=True)
        self.playlists = self.get_content()
        self.num_playlists = len(self.playlists)
                
        self.playlists.sort(key=self.get_idx) # sort playlists to keep order as arranged in Spotify library

    def get_title(self):
        return "Playlists"

    def get_content(self):
        return spotify_manager.DATASTORE.getAllSavedPlaylists()

    def get_idx(self, e): # function to get idx from UserPlaylist for sorting
        if type(e) == spotify_manager.UserPlaylist: # self.playlists also contains albums as it seems and they don't have the idx value
            return e.idx
        else:
            return 0

    def total_size(self):
        return self.num_playlists

    @lru_cache(maxsize=15)
    def page_at(self, index):
        return SinglePlaylistPage(self.playlists[index], self)

class SettingsPage(MenuPage):
    def __init__(self, previous_page):
        # Call the parent constructor
        super().__init__("Settings", previous_page, has_sub_page=True)
        self.logger = logging.getLogger(__name__)

        # Create mock data for devices
        self.mock_devices = [
            UserDevice("device-id-1", "Living Room Speaker", True),
            UserDevice("device-id-2", "Kitchen Echo", False),
            UserDevice("device-id-3", "Bedroom Sonos", True)
        ]

        # Define the menu items that will be displayed on the Settings page
        self.menu_items = ["Devices"]
        
    def get_content(self):
        # This method provides the top-level menu items for the Settings page
        return self.menu_items
        
    def page_at(self, index):
        self.logger.info(f"Settings.page_at({index}) called.")
        if index == 0:  # The "Devices" menu item is at index 0
            self.logger.info("Creating DevicesPage.")
            # Pass the list of mock devices to the new DevicesPage
            return DevicesPage(self.mock_devices, self)
        else:
            self.logger.error(f"IndexError: Invalid index {index} for settings menu.")
            return ErrorPage("Setting not found", self)

class DevicesPage(MenuPage):
    def __init__(self, device_list, previous_page):
        # Call parent constructor correctly
        super().__init__("Devices", previous_page, has_sub_page=True)
        self.device_list = device_list
        self.menu_items = [device.name for device in self.device_list]

    def get_content(self):
        # This page displays its own simple menu items
        return self.menu_items
    
    def page_at(self, index):
        self.logger.info(f"Devices.page_at({index}) called.")
        try:
            device = self.device_list[index]
            self.logger.info(f"Creating DeviceDetailsPage for device '{device.name}'.")
            # Pass the individual device object to the DeviceDetailsPage constructor
            return DeviceDetailsPage(device, self)
        except IndexError:
            self.logger.error(f"IndexError: Invalid index {index} for device list.")
            return ErrorPage("Device not found", self)


class DeviceDetailsPage(MenuPage):     
    def __init__(self, device_data, previous_page):
        # Call parent constructor correctly, using the specific device's name
        super().__init__(device_data.name, previous_page, has_sub_page=False)
        self.logger = logging.getLogger(__name__)

        # Store the individual device data
        self.device_data = device_data

        # Build the menu items dynamically based on the device's state
        status = "Connected" if self.device_data.is_active else "Disconnected"
        self.menu_items = [f"Status: {status}", f"ID: {self.device_data.id}"]

    def get_content(self):
        # This page displays its own simple menu items
        return self.menu_items
    
    def nav_select(self):
        # For this page, "selecting" an item just stays on the same page
        return self
    
class AlbumsPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("Albums", previous_page, has_sub_page=True)
        self.logger = logging.getLogger(__name__)

    def get_content(self):
        self.logger.info("AlbumsPage.get_content called.")
        albums = spotify_manager.DATASTORE.getAllSavedAlbums()
        self.logger.info(f"AlbumsPage.get_content returned {len(albums)} albums.")
        return albums

    def total_size(self):
        # Add logging to check the total size
        size = len(self.get_content())
        self.logger.info(f"AlbumsPage.total_size() called, returning {size}")
        return size
        
    def page_at(self, index):
        self.logger.info(f"AlbumsPage.page_at({index}) called.")
        try:
            album_data = self.get_content()[index]
            album_name = album_data['album'].name
            self.logger.info(f"Creating SingleAlbumPage for album '{album_name}'.")
            return SingleAlbumPage(album_data, self)
        except IndexError:
            self.logger.error(f"IndexError: Invalid index {index} for albums list.")
            return ErrorPage("Album not found", self)

class SingleAlbumPage(MenuPage):
    def __init__(self, album_data, previous_page):
        super().__init__(album_data['album'].name, previous_page, has_sub_page=True)
        self.album_data = album_data

    def get_content(self):
        return self.album_data['tracks']

    def total_size(self):
        return self.album_data['album'].track_count

    def page_at(self, index):
        track = self.get_content()[index]
        album_uri = self.album_data['album'].uri
        command = NowPlayingCommand(lambda: spotify_manager.play_from_album(album_uri, track.uri, None))
        return NowPlayingPage(self, track.title, command)
    
class SearchResultsPage(MenuPage):
    def __init__(self, previous_page, results):
        super().__init__("Search Results", previous_page, has_sub_page=True)
        self.results = results
        tracks, albums, artists = len(results.tracks), len(results.albums), len(results.artists)
        # Add 1 to each count (if > 0) to make room for section header line items 
        self.tracks = tracks + 1 if tracks > 0 else 0
        self.artists = artists + 1 if artists > 0 else 0
        self.albums = albums + 1 if albums > 0 else 0
        self.total_count = self.tracks + self.albums + self.artists
        self.index = 1
        # indices of the section header line items
        self.header_indices = [0, self.tracks, self.artists + self.tracks]

    def total_size(self):
        return self.total_count

    def page_at(self, index):
        if self.tracks > 0 and index == 0:
            return PlaceHolderPage("TRACKS", self, has_sub_page=False, is_title=True)
        elif self.artists > 0 and index == self.header_indices[1]:
            return PlaceHolderPage("ARTISTS", self, has_sub_page=False, is_title=True)
        elif self.albums > 0 and index == self.header_indices[2]:
            return PlaceHolderPage("ALBUMS", self, has_sub_page=False, is_title=True)
        elif self.tracks > 0 and  index < self.header_indices[1]:
            track = self.results.tracks[index - 1]
            command = NowPlayingCommand(lambda: spotify_manager.play_track(track.uri))
            return NowPlayingPage(self, track.title, command)
        elif self.albums > 0 and  index < self.header_indices[2]:
            artist = self.results.artists[index - (self.tracks + 1)]
            command = NowPlayingCommand(lambda: spotify_manager.play_artist(artist.uri))
            return NowPlayingPage(self, artist.name, command)
        else:
            album = self.results.albums[index - (self.artists + self.tracks + 1)]
            tracks = self.results.album_track_map[album.uri]
            return InMemoryPlaylistPage(album, tracks, self)

    def get_index_jump_up(self):
        if self.index + 1 in self.header_indices:
            return 2
        return 1

    def get_index_jump_down(self):
        if self.index - 1 in self.header_indices:
            return 2
        return 1

class NewReleasesPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("New Releases", previous_page, has_sub_page=True)

    def get_content(self):
        return spotify_manager.DATASTORE.getAllNewReleases()

    def page_at(self, index):
        # This is a placeholder. You'll need to implement
        # the correct logic for rendering a new release album page.
        album_data = self.get_content()[index]
        album_obj = album_data['album']
        return SingleAlbumPage(album_obj, self)

class ArtistsPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("Artists", previous_page, has_sub_page=True)
        self.logger = logging.getLogger(__name__)
        self.title = "Artists"

    def get_content(self):
        """Returns the list of artist names for display in the menu."""
        # This will fetch all artists from your data store
        return [artist.name for artist in spotify_manager.DATASTORE.getArtists()]

    def total_size(self):
        return spotify_manager.DATASTORE.getArtistCount()

    def page_at(self, index):
        """Navigates to the SingleArtistPage for the selected artist."""
        try:
            # Get the full artist object
            artist = spotify_manager.DATASTORE.getArtist(index)
            self.logger.info(f"Navigating to SingleArtistPage for artist '{artist.name}'.")
            # Return the SingleArtistPage, passing the artist name and the previous page
            return SingleArtistPage(artist.name, self)
        except IndexError:
            self.logger.error(f"IndexError: Invalid index {index} for artist list.")
            return ErrorPage("Artist not found", self)


class SingleArtistPage(MenuPage):
    def __init__(self, artistName, previous_page):
        super().__init__(artistName, previous_page, has_sub_page=True)
    
    def get_content(self):
        # Example implementation: display static menu items
        # Replace this with logic to get the artist's albums or info
        return ["Top Tracks", "Albums", "Related Artists"]
    
class SinglePlaylistPage(MenuPage):
    def __init__(self, playlist, previous_page):
        # Extract the UserPlaylist object from the dictionary
        playlist_obj = playlist['playlist']

        # The regex pattern is constant and can be defined once outside the method
        regex_pattern = re.compile(pattern="["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
                            "]+", flags=re.UNICODE)

        super().__init__(regex_pattern.sub(r'', playlist_obj.name), previous_page, has_sub_page=True)
        
        # Correctly set self.playlist to the UserPlaylist object
        self.playlist = playlist_obj
        # You can set self.tracks here or retrieve them on demand
        self.tracks = None

    def get_tracks(self):
        if self.tracks is None:
            self.tracks = spotify_manager.DATASTORE.getPlaylistTracks(self.playlist.uri)
        return self.tracks

    def total_size(self):
        return self.playlist.track_count

    def page_at(self, index):
        track = self.get_tracks()[index]
        command = NowPlayingCommand(lambda: spotify_manager.play_from_playlist(self.playlist.uri, track.uri, None))
        return NowPlayingPage(self, track.title, command)

class SingleShowPage(MenuPage):
    def __init__(self, show_data, previous_page):
        show_obj = show_data['show']
        super().__init__(show_obj.name, previous_page, has_sub_page=True)
        self.show = show_obj
        self.episodes = None

    def get_episodes(self):
        if self.episodes is None:
            self.episodes = spotify_manager._redis_datastore.getShowEpisodesUri(self.show.uri)
        return self.episodes

    def total_size(self):
        return self.show.episode_count

    def page_at(self, index):
        episode = self.get_episodes()[index]
        command = NowPlayingCommand(lambda: spotify_manager.play_from_show(self.show.uri, episode.uri, None))
        return NowPlayingPage(self, episode.name, command)

class InMemoryPlaylistPage(SinglePlaylistPage):
    def __init__(self, playlist, tracks, previous_page):
        super().__init__(playlist, previous_page)
        self.tracks = tracks

class SingleTrackPage(MenuPage):
    def __init__(self, track, previous_page, playlist = None, album = None):
        super().__init__(track.title, previous_page, has_sub_page=False)
        self.track = track
        self.playlist = playlist
        self.album = album

    def render(self):
        r = super().render()
        print("render track")
        context_uri = self.playlist.uri if self.playlist else self.album.uri
        spotify_manager.play_from_playlist(context_uri, self.track.uri, None)
        return r

class SingleEpisodePage(MenuPage):
    def __init__(self, episode, previous_page, show = None):
        super().__init__(episode.name, previous_page, has_sub_page=False)
        self.episode = episode
        self.show = show

    def render(self):
        r = super().render()
        print("render episode")
        context_uri = self.show.uri
        spotify_manager.play_from_show(context_uri, self.episode.uri, None)
        return r

class SavedTracksPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("Saved Tracks", previous_page, has_sub_page=True)

    def total_size(self):
        return spotify_manager.DATASTORE.getSavedTrackCount()

    def page_at(self, index):
        # play track
        return SingleTrackPage(spotify_manager.DATASTORE.getSavedTrack(index), self)

class PlaceHolderPage(MenuPage):
    def __init__(self, header, previous_page, has_sub_page=True, is_title = False):
        super().__init__(header, previous_page, has_sub_page, is_title)

class RootPage(MenuPage):
    def __init__(self, previous_page):
        super().__init__("sPot", previous_page, has_sub_page=True)
        self.logger = logging.getLogger(self.__class__.__name__) 
        
        self.pages = [
            ArtistsPage(self),
            #AlbumsPage(self),
            #NewReleasesPage(self),
            #PlaylistsPage(self),
            #ShowsPage(self),
            #SearchPage(self),
            #SettingsPage(self),            
            #NowPlayingPage(self, "Now Playing", NowPlayingCommand())
        ]

        self.logger.info(f"Main menu created with {len(self.pages)} items.")
        for page in self.pages:
            # Change 'header' to 'title'
            self.logger.info(f"  - Page added: {page.title}")

        self.index = 0
        self.page_start = 0

    def get_content(self):
        pages = self.get_pages()
        # Ensure this method returns titles for the menu
        return [page.title for page in pages]
    
    def get_pages(self):
        pages_list = self.pages
        # If there is no song playing, check if there's more than one page before slicing
        if not spotify_manager.DATASTORE.now_playing and len(pages_list) > 1:
            return pages_list[:-1]
        return pages_list
    
    def total_size(self):
        return len(self.get_pages())

    def page_at(self, index):
        pages = self.get_pages()
        if 0 <= index < len(pages):
            selected_page = pages[index]
            # Change 'header' to 'title'
            self.logger.info(f"Accessing page at index {index}: {selected_page.title}")
            return selected_page
        else:
            self.logger.warning(f"Invalid page index requested: {index}")
            return None
        
    def nav_select(self):
        pages = self.get_pages()
        index = self.index
        if 0 <= index < len(pages):
            return pages[index]
        return self # Stay on the same page if index is out of bounds