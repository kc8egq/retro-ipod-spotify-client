import redis
import pickle
from functools import lru_cache 
import logging

class Datastore():
    def __init__(self):
        self.now_playing = None
        self.r = redis.Redis()
        self.logger = logging.getLogger(__name__)
        
    def getPlaylistCount(self):
        return len(self.r.keys("playlist-index:*"))

    def getSavedTrackCount(self):
        return len(self.r.keys("track:*"))

    def getArtistCount(self):
        return len(self.r.keys("artist:*"))

    def getAlbumCount(self):
        return len(self.r.keys("album-index:*"))

    def getNewReleasesCount(self):
        return len(self.r.keys("nr-index:*"))

    def getShowsCount(self):
        return len(self.r.keys("show-index:*"))

    def setShow(self, show, episodes, index = -1):
        show_id = show.uri.split(":")[-1]
        self.r.set("show-uri:"+str(show_id), pickle.dumps(show))
        self.r.set("show-episodes:"+str(show_id), pickle.dumps(episodes))
        if(index > -1):
            self.r.set("show-index:"+str(index), show_id)

    def setNewRelease(self, album, tracks, index = -1):
        album_id = album.uri.split(":")[-1]
        self.r.set(f"nr-uri:{album_id}", pickle.dumps(album))
        # Correct the key prefix here from "playlist-tracks" to "nr-tracks"
        self.r.set(f"nr-tracks:{album_id}", pickle.dumps(tracks))
        if (index > -1):
            self.r.set(f"nr-index:{index}", album_id)

    def setAlbum(self, album, tracks, index=-1):
        album_id = album.uri.split(":")[-1]
        self.r.set(f"album-uri:{album_id}", pickle.dumps(album))
        # Change the key to "album-tracks"
        self.r.set(f"album-tracks:{album_id}", pickle.dumps(tracks))
        if (index > -1):
            self.r.set("album-index:"+str(index), album_id)

    def setPlaylist(self, playlist, tracks, index=-1):
        playlist_id = playlist.uri.split(":")[-1]
        self.r.set(f"playlist-uri:{playlist_id}", pickle.dumps(playlist))
        self.r.set(f"playlist-tracks:{playlist_id}", pickle.dumps(tracks))
        if index > -1:
            self.r.set(f"playlist-index:{index}", playlist_id)

    def setArtist(self, index, artist):
        self.r.set("artist:"+str(index), pickle.dumps(artist))
    
    @lru_cache(maxsize=50)
    def getShow(self, index):
        show_uri = self.r.get("show-index:"+str(index))
        if(show_uri is None):
            return None
        return self.getShowUri(show_uri.decode('utf-8'))

    @lru_cache(maxsize=50)
    def getPlaylist(self, index):
        playlist_uri_bytes = self.r.get("playlist-index:"+str(index))
        if playlist_uri_bytes is None:
            return None

        playlist_uri = playlist_uri_bytes.decode('utf-8')

        return self.getPlaylistUri(playlist_uri)

    @lru_cache(maxsize=50)
    def getShowEpisodesUri(self, show_uri):
        show_id = show_uri.split(":")[-1]
        episodes = self.r.get(f"show-episodes:{show_id}")
        if episodes:
            return pickle.loads(episodes)
        return []

    def getShowEpisodes(self, show_uri):
        show_id = show_uri.split(":")[-1]
        pickled_sh = self.r.get("show-episodes:"+str(show_id))
        if(pickled_sh is None):
            return None
        return pickle.loads(pickled_sh)

    def getPlaylistTracks(self, playlist_uri):
        tracks = self.r.get("playlist-tracks:" + playlist_uri.split(":")[-1])
        if tracks:
            return pickle.loads(tracks)
        return []

    @lru_cache(maxsize=50)
    def getAlbum(self, index):
        album_uri = self.r.get("album-index:"+str(index))
        if (album_uri is None):
            return None
        return self.getAlbumUri(album_uri.decode('utf-8'))

    @lru_cache(maxsize=50)
    def getNewRelease(self, index):
        album_uri = self.r.get("nr-index:"+str(index))
        if (album_uri is None):
            return None
        return self.getNewReleaseUri(album_uri.decode('utf-8'))

    @lru_cache(maxsize=50)
    def getShowUri(self, uri):
        show_id = str(uri).split(":")[-1]
        pickled_sh = self.r.get("show-uri:"+str(show_id))
        if(not pickled_sh):
            return None
        return pickle.loads(pickled_sh)

    @lru_cache(maxsize=50)
    def getPlaylistUri(self, playlist_uri):
        playlist_obj_bytes = self.r.get(f"playlist-uri:{playlist_uri}")
        
        if playlist_obj_bytes:
            tracks_bytes = self.r.get(f"playlist-tracks:{playlist_uri}")
            if tracks_bytes:
                playlist_obj = pickle.loads(playlist_obj_bytes)
                tracks = pickle.loads(tracks_bytes)
                return {'playlist': playlist_obj, 'tracks': tracks}
        
        self.r.delete(f"playlist-uri:{playlist_uri}")
        self.r.delete(f"playlist-tracks:{playlist_uri}")
        
        return None

    @lru_cache(maxsize=50)
    def getAlbumUri(self, uri):
        album_id = str(uri).split(":")[-1]
        pickled_pl = self.r.get(f"album-uri:{album_id}")
        if (not pickled_pl):
            return None
        return pickle.loads(pickled_pl)

    @lru_cache(maxsize=50)
    def getNewReleaseUri(self, uri):
        album_id = str(uri).split(":")[-1]
        pickled_pl = self.r.get("nr-uri:"+str(album_id))
        if (not pickled_pl):
            return None
        return pickle.loads(pickled_pl)

    def getArtist(self, index):
        pickled_pl = self.r.get("artist:"+str(index))
        return pickle.loads(pickled_pl)

    def setSavedTrack(self, index, track):
        self.r.set(f"track:{index}", pickle.dumps(track))

    def getSavedTrack(self, index):
        pickled_pl = self.r.get("track:"+str(index))
        return pickle.loads(pickled_pl)


    def getAllUserDevices(self):
        # Scan for all keys matching the 'device:*' pattern
        device_keys = self.r.keys("device:*")
        devices = []
        for key in device_keys:
            value = self.r.get(key)
            if value:
                devices.append(pickle.loads(value))
        return devices
    
    def clearDevices(self):
        # Delete all keys matching the 'device:*' pattern
        for key in self.r.keys("device:*"):
            self.r.delete(key)
        self.logger.info("All devices cleared from Redis.")

    def _getSavedItem(self, key):
        # Assuming the key passed is an nr-uri key
        album_id = key.decode('utf-8').split(':')[-1]
        
        # Fetch the full album object
        pickled_album = self.r.get(f"nr-uri:{album_id}")
        album_obj = pickle.loads(pickled_album)
        
        # Fetch the track data
        pickled_tracks = self.r.get(f"nr-tracks:{album_id}")
        tracks_obj = pickle.loads(pickled_tracks)
        
        return {'album': album_obj, 'tracks': tracks_obj}

    def getAllSavedPlaylists(self):
        playlist_keys = self.r.keys("playlist-index:*")
        playlists_data = []
        for key in playlist_keys:
            index = int(key.decode('utf-8').split(':')[-1])
            playlist_id_bytes = self.r.get(key)
            if playlist_id_bytes:
                playlist_id = playlist_id_bytes.decode('utf-8')
                playlist_obj = pickle.loads(self.r.get(f"playlist-uri:{playlist_id}"))
                tracks = pickle.loads(self.r.get(f"playlist-tracks:{playlist_id}"))
                playlists_data.append({'playlist': playlist_obj, 'tracks': tracks})
        return playlists_data

    def getAllSavedAlbums(self):
        self.logger.info("Attempting to get all saved albums.")
        album_keys = self.r.keys("album-index:*")
        self.logger.info(f"Found {len(album_keys)} album index keys.")

        albums_data = []
        for key in album_keys:
            album_id_bytes = self.r.get(key)
            if album_id_bytes:
                album_id = album_id_bytes.decode('utf-8')
                self.logger.info(f"Processing album-id: {album_id}")
                album_obj_bytes = self.r.get(f"album-uri:{album_id}")
                tracks_bytes = self.r.get(f"album-tracks:{album_id}")

                if album_obj_bytes and tracks_bytes:
                    album_obj = pickle.loads(album_obj_bytes)
                    tracks = pickle.loads(tracks_bytes)
                    albums_data.append({'album': album_obj, 'tracks': tracks})
                    self.logger.info(f"Successfully loaded album '{album_obj.name}' with {len(tracks)} tracks.")
                else:
                    self.logger.warning(f"Failed to find complete data for album-id: {album_id}. Missing album_obj or tracks.")

        self.logger.info(f"Returning {len(albums_data)} albums.")
        return albums_data

    def getAllNewReleases(self):
        return list(map(lambda idx: self._getSavedItem(idx), self.r.keys("nr-uri:*")))

    def getAllSavedShows(self):
        show_keys = self.r.keys("show-index:*")
        shows_data = []
        for key in show_keys:
            index = int(key.decode('utf-8').split(':')[-1])
            show_id_bytes = self.r.get(key)
            if show_id_bytes:
                show_id = show_id_bytes.decode('utf-8')
                show_obj = pickle.loads(self.r.get(f"show-uri:{show_id}"))
                episodes = pickle.loads(self.r.get(f"show-episodes:{show_id}"))
                shows_data.append({'show': show_obj, 'episodes': episodes})
        return shows_data

    def getAllSavedArtists(self):
        artist_keys = self.r.keys("artist:*")
        artists_data = []
        for key in artist_keys:
            artist_obj = pickle.loads(self.r.get(key))
            artists_data.append(artist_obj)
        return artists_data
    
    def clear(self):
        self.r.flushdb()