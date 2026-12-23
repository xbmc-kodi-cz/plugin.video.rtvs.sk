# -*- coding: UTF-8 -*-
# /*
# *      Copyright (C) 2013 Maros Ondrasek
# *      Update        2022 Jastrab
# *
# *  This Program is free software; you can redistribute it and/or modify
# *  it under the terms of the GNU General Public License as published by
# *  the Free Software Foundation; either version 2, or (at your option)
# *  any later version.
# *
# *  This Program is distributed in the hope that it will be useful,
# *  but WITHOUT ANY WARRANTY; without even the implied warranty of
# *  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# *  GNU General Public License for more details.
# *
# *  You should have received a copy of the GNU General Public License
# *  along with this program; see the file COPYING.  If not, write to
# *  the Free Software Foundation, 675 Mass Ave, Cambridge, MA 02139, USA.
# *  http://www.gnu.org/copyleft/gpl.html
# *
# */

import re
import unicodedata
import urllib

#Python 2
try: 
    import cookielib
    import urllib2
    import sys
    reload(sys)  # Reload does the trick!
    sys.setdefaultencoding('UTF8')
#Python 3
except:
    import http.cookiejar
    cookielib = http.cookiejar
    urllib2 = urllib.request


import calendar
from datetime import date, datetime
import util
from provider import ContentProvider
import json
import xbmc, xbmcaddon, xbmcgui

DOMAIN = 'stvr.sk'
HOST = 'https://www.' + DOMAIN
IMAGES = ''

START_AZ = 'id=\"tv-archiv-results\"'
END_AZ = '<div class="footer'
AZ_ITER_RE = r'<div class=\"[^\"]*tv-archiv__item\"[^>]*>\s*<a href=\"(?P<url>[^\"]+)\"[^>]*>.*?<img src=\"(?P<img>[^\"]+)\"[^>]*/?>.*?<h[23][^>]*>(?P<title>[^<]+)<\/h[23]>'

# Cely zoznam relacii na dane pismeno; limit je pocet relacii na zaner a stranu (server povoli max. 48)
AZ_CHUNK_URL = HOST + '/chunk/tv-archiv?charindex=001:008&path_url=televizia/archiv&l=%s'
AZ_MAX_PAGES = 20

# Starsie epizody maju audiokomentar uvedeny, ale v streame nie je
AUDIODESC_SINCE = '2022'

# Jazykove verzie jednej relacie, napr. "Dobrý deň, Patria (česky)" alebo "Od prameňa – Rusínsky"
LANG_SUFFIX_RE = r'^(?P<base>.+?)\s*(?:\((?P<lang1>[^()]+)\)|\s[-–]\s*(?P<lang2>[^-–]+))$'
LANGUAGES = ('anglicky', 'bulharsky', 'cesky', 'francuzsky', 'goralsky', 'chorvatsky', 'madarsky', 'moravsky',
             'narodnostny', 'narodnostny magazin', 'nemecky', 'polsky', 'romsky', 'rusinsky', 'rusky', 'slovensky',
             'srbsky', 'ukrajinsky', 'vietnamsky', 'zidovsky')

START_AZ_RADIO = '<li class=\"list--radio-series__list list__headers\">'
END_AZ_RADIO = '<div class="footer'
AZ_ITER_RE_RADIO = r'title=\"(?P<title>[^\"]+)\" href=\"(?P<url>[^\"]+)\".+?__station[^"]+">(?P<station>[^\t]+).+?__series">(?P<series>[^<]+).+?__date">(?P<date>[^<]+)'

SCHEDULE_CARD_RE = r'data-id=\"(\d+)\"[^>]*>\s*<span class=\"tvp-card__time\">(\d+:\d+)<'

START_DATE_RADIO = '<li class=\"list--radio-series__list list__headers\">'
END_DATE_RADIO = '<div class=\"box box--live\">'
DATE_ITER_RE_RADIO = r'title=\"(?P<title>[^\"]+)\" href=\"(?P<url>[^\"]+)\".+?__station">(?P<station>[^\t]+).+?__series">(?P<series>[^<]+).+?__date">(?P<date>[^<]+)'


RADIO_STATION_ITER_RE = r'<a class=\"[^\"]*playRadio[^\"]*\" href=\"(?P<url>[^\"]+)\" title=\"(?P<title>[^\"]+)\"'

RADIO_EXTRA_START = 'class=\"router--archive-extra\">'
RADIO_EXTRA_END = '<!-- ROZHLASOVE STANICE-->'
RADIO_EXTRA_ITER_RE = r'title=\"(?P<title>[^\"]+).*?href=\"(?P<url>[^\"]+)\".+?subtitle\">(?P<subtitle>[^<]+|)'

RADIO_PLUS_START = '<table width=\"100%\">'
RADIO_PLUS_END = '</table>'
RADIO_PLUS_ITER_RE = r'src=\"(?P<img>[^\"]+)\".*?<a class=\"a210_page a210_page\" title=\"(?P<title>[^\"]+)\" href=\"(?P<url>[^\"]+)\".*?(?:<br \/>|<\/b>)\((?P<popis>[^\)]+)\)'

RADIO_PLUS_START_CAST = '<div class=\"col-12 col-md-8 article__body\">'
RADIO_PLUS_END_CAST = '<!-- ROZHLASOVE STANICE-->'
RADIO_PLUS_ITER_RE_CAST = r'<strong class="player-title">(?P<title>[^\<]+)<\/strong>.*?loading="lazy" src="(?P<url>[^\"]+)'
RADIO_PLUS_ITER_RE_CAST2 = r'title="(?P<title0>[^"]+)" href="(?P<url>[^"]+)".*?>(?P<title>[^<]+)<'


RADIO_PLUS_START_CAST2 = '<!-- LAVA STRANA -->'
RADIO_PLUS_ITER_RE_CAST22 = r'<picture>.*?source srcset="(?P<img>[^"]+)".*?article__body">(?P<desc>.*?)<\/p>'

RADIO_PLUS_START_CAST3 = '<!-- CONTENT -->'
RADIO_PLUS_END_CAST3 = '<!-- ROZHLASOVE STANICE-->'
RADIO_PLUS_ITER_RE_CAST3 = r'<picture>.*?source srcset="(?P<img>[^"]+)".*?article__body">(?P<desc>.*?)<strong class="player-title">(?P<title>[^\<]+)<\/strong>.*?loading="lazy" src="(?P<url>[^\"]+)'

START_LISTING = '<div class=\'calendar modal-body\'>'
END_LISTING = '</table>'
LISTING_PAGER_RE = '<a class=\'prev calendarRoller\' href=\'(?P<prevurl>[^\']+)\'.+?<a class=\'next calendarRoller\' href=\'(?P<nexturl>[^\']+)'
LISTING_DATE_RE = r'<div class=\'calendar-header\'>\s+.*?<h6>(?P<date>[^<]+)</h6>'
LISTING_ITER_RE = r'<td class=(\"day\"|\"active day\")>\s+<a href=[\'\"](?P<url>[^\"^\']+)[\"\'].*?>(?P<daynum>[\d]+)</a>\s+</td>'

# Archiv radia ma kalendar po mesiacoch (JSON) -- naraz sa nacita RADIO_MONTHS mesiacov
RADIO_MONTHS = 12
RADIO_MAX_WINDOWS = 3  # kolkokrat sa bez epizod posunut dalej do minulosti
RADIO_OLDEST_YEAR = 2005
RADIO_CALENDAR_URL = HOST + '/json/snippet_radio_archive_series_calendar.json?id=%s&m=%d-%d'
RADIO_CALENDAR_PREV_RE = r'snippet_radio_archive_series_calendar\.json\?id=\d+&(?:amp;)?m=(?P<year>\d+)-(?P<month>\d+)'
RADIO_CALENDAR_DAY_RE = r'<a href=[\'\"](?P<url>/radio/archiv/\d+/\d+)[\'\"][^>]*>(?P<day>\d+)</a>'
RADIO_PEREX_RE = r'<div class="article__perex">(?P<plot>.*?)</div>'

EPISODE_RE = r'<div class="article__header">\s*<h[12] class="page__title">(?P<title>[^<]+)</h[12]>(?:\s*<div class="article__date-name(?: article__date-name--valid)?">.*?(?P<plot>\d{1,2}.\d{1,2}.\d{4}))?'

# Vyber roka/serie poradu ("Vsetky serie" / 2026 / 2025 / ...) -- kazda opcia ma
# svoje vlastne 's' id pre /json/tv/archiv (viz list_show)
SERIES_SELECT_RE = r'<select[^>]*id=\"filter_series\"[^>]*>(?P<options>.*?)</select>'
SERIES_OPTION_RE = r'<option value=\"(?P<value>\d+)\"[^>]*>\s*(?P<label>[^<]+?)\s*</option>'

# Archiv TV podla zanru (/televizia/archiv/{slug}) -- rovnaka polozka-znacka ako
# AZ/datum (tv-archiv__item), ale stranka aj /chunk/tv-archiv (dalsie strany cez
# infinite scroll) davaju kazda zanru ine 't'/'node'/'sub' parametre (viz list_genre)
GENRES = [
    ('filmy', 'Filmy'),
    ('serialy', 'Seriály'),
    ('dokument', 'Dokument'),
    ('publicistika', 'Publicistika'),
    ('spravodajstvo', 'Spravodajstvo'),
    ('sport', 'Šport'),
    ('zabava', 'Zábava'),
    ('hudba', 'Hudba'),
    ('vzdelavanie', 'Vzdelávanie'),
    ('nabozenstvo', 'Náboženstvo'),
    ('umenie', 'Umenie'),
]
GENRE_CHUNK_PARAMS_RE = r'data-chunk-base-params=\"(?P<params>[^\"]+)\"'
GENRE_ROWS_ALL_RE = r'data-rows-all=\"(?P<rows>\d+)\"'
GENRE_MAX_ALL = 100
SECTION_MORE_RE = r'<a href=\"/televizia/archiv/(?P<slug>[^\"/]+)\" data-item-name=\"Zobraziť viac\"'
SEARCH_BATCH = 20  # tolko relacii vrati vyhladavanie naraz
SEARCH_PAGE = 2 * SEARCH_BATCH

DAY_NAMES = ('pondelok', 'utorok', 'streda', 'štvrtok', 'piatok', 'sobota', 'nedeľa')
DAY_NAMES_RECENT = ('dnes', 'včera')

def _channel_order(name):
    known = ('Jednotka', 'Dvojka', ':24', '24', 'Šport')
    return (known.index(name) if name in known else len(known), name)
GENRE_PAGE_LIMIT_RE = r'data-page-limit=\"(?P<limit>\d+)\"'

COLOR_START = '[COLOR FFB2D4F5]'
COLOR_END = '[/COLOR]'

def to_unicode(text, encoding='utf-8'):
    return text

def get_streams_from_manifest_url(url):
    result = []
    manifest = util.request(url)
    for m in re.finditer(r'^#EXT-X-STREAM-INF:(?P<info>.+)\n(?P<chunk>.+)', manifest, re.MULTILINE):
        stream = {}
        stream['quality'] = '???'
        stream['bandwidth'] = 0
        for info in re.split(r''',(?=(?:[^'"]|'[^']*'|"[^"]*")*$)''', m.group('info')):
            key, val = info.split('=', 1)
            if key == "BANDWIDTH":
                stream['bandwidth'] = int(val)
            if key == "RESOLUTION":
                stream['quality'] = val.split("x")[1] + "p"
        stream['url'] = url[url.find(':')+1:url.find('/')] + m.group('chunk')
        result.append(stream)
    result.sort(key=lambda x:x['bandwidth'], reverse=True)
    # Dalsie zvukove stopy (audiokomentar) su len v celom manifeste. Kodi z neho vzdy
    # vyberie najvyssiu kvalitu, preto sa ponuka iba pri nej.
    if result and len(re.findall(r'^#EXT-X-MEDIA:TYPE=AUDIO', manifest, re.MULTILINE)) > 1:
        result[0]['manifest_url'] = url
    return result

def _fix_date(date):
    print (date)
    # return date
    if date[0] == ' ':
        date = date[1:]
    brb = date.split(' ')
    d, m, y = brb[0].split('.')
    if len(d) == 1: d = '0' + d
    if len(m) == 1: m = '0' + m
    if len(brb) > 1:
        return '{}.{}.{} {} '.format(d, m, y, brb[1])
    else:
        return '{}.{}.{}'.format(d, m, y)

def _live_title(title, start, stop):
    # "Nazov - od 09:44" -> "Nazov (09:44 - 11:19)"
    try:
        start, stop = [datetime.fromtimestamp(int(t) / 1000).strftime('%H:%M') for t in (start, stop)]
    except (TypeError, ValueError):
        return title
    return '%s (%s - %s)' % (re.sub(r' - od \d+:\d+$', '', title), start, stop)

def _day_label(day, today):
    days_ago = (today - day).days
    name = DAY_NAMES_RECENT[days_ago] if days_ago < len(DAY_NAMES_RECENT) else DAY_NAMES[day.weekday()]
    return '%s (%s)' % (day.strftime('%d.%m.%Y'), name)

def _fix_space(text):
    # text = re.sub('^[ \t]{1,}|[ \t]{1,}$', '', text)
    text = re.sub('^[ \t\r\n]{1,}|[ \t\r\n]{1,}$', '', text)
    return text

def _fix_chars(text):
    text = re.sub('<br ?/>|<br ?>', '\n', text)
    text = re.sub('<.*?>', '', text)
    return text

def _sort_key(title):
    # abecedne bez ohladu na velkost pismen, diakritiku a uvodzovky na zaciatku
    text = unicodedata.normalize('NFKD', title.casefold())
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return re.sub(r'^\W+', '', text)

def _split_language(title):
    # vrati (nazov bez jazyka, jazyk), alebo (title, None), ak nejde o jazykovu verziu
    m = re.match(LANG_SUFFIX_RE, title)
    if m:
        lang = (m.group('lang1') or m.group('lang2')).strip()
        if _sort_key(lang) in LANGUAGES:
            return m.group('base').strip(), lang.lower()
    return title, None

class RtvsContentProvider(ContentProvider):

    data_json = None
    sort = None  # podla coho sa da posledny zoznam v Kodi triedit: 'title', 'date' alebo None
    show_audiodesc = False  # oznacit v zozname epizody s audiokomentarom

    def __init__(self, username=None, password=None, filter=None, tmp_dir='/tmp'):
        ContentProvider.__init__(self, DOMAIN, f'{HOST}/televizia/archiv', username, password, filter, tmp_dir)
        opener = urllib2.build_opener(urllib2.HTTPCookieProcessor(cookielib.LWPCookieJar()))
        urllib2.install_opener(opener)

    def _fix_url(self, url):
        if url.startswith(('/json/', '/televizia/archiv/', '/radio/archiv/')):
            return HOST + url
        return self._url(url)

    def _fix_url_radio(self, url):
        # self.info('_fix_url_radio url=' + url)
        if url.startswith('/json/') or url.startswith('/radio/archiv/'):
            return HOST + url
        return self._url(url)

    def _get_url(self, radio=False):
        url = f'{HOST}/televizia/archiv'
        if radio:
            url = f'{HOST}/radio/archiv'
        return url

    def capabilities(self):
        return ['categories', 'resolve', 'search', '!download']

    def list(self, url):
        self.info('== list ==')
        self.info('url=' + url )
        self.info('base_url=' + self.base_url)

        if url.find('#az#') == 0:
            return self.az()

        elif url.find('#az_radio#') == 0:
            return self.az_radio()

        elif url.find('#genre_list#') == 0:
            return self.genres()

        elif url.find('#genre#') == 0:
            slug, page_num, base_params = url.split('#')[-1].split('|', 2)
            return self.list_genre(slug, int(page_num), base_params)

        elif url.find('#live#') == 0:
            return self.live()

        elif url.find("#date_radio#") == 0:
            d = re.search('#date(?:_radio|)#(?P<month>[\d]{1,2})\.(?P<year>[\d]{4})', url)
            month = d.group('month')
            year = d.group('year')
            self.base_url = self._get_url(True)
            return self.date_radio(int(year), int(month))

        elif url.find("#date#") == 0:
            month, year = url.split('#')[-1].split('.')
            self.base_url = self._get_url()
            return self.date(int(year), int(month))

        elif url.find('#day#') == 0:
            day, channel = url[len('#day#'):].split('|', 1)
            return self.list_date(day, channel)

        elif url.find('#search#') == 0:
            start, keyword = url[len('#search#'):].split('|', 1)
            return self.search(keyword, int(start))

        elif url.find('#recommended#') == 0:
            return self.recommended()

        elif url.find('#languages#') == 0:
            return self.list_languages(json.loads(urllib.parse.unquote(url[len('#languages#'):])))

        elif url.find('#shows#') == 0:
            return self.list_shows(url[len('#shows#'):].split(','))

        elif url.find("#episodes_radio#") == 0:
            series_id, year, month = url.split('#')[-1].split('.')
            return self.list_episodes_radio(series_id, int(year), int(month))

        elif url.find('#year#') == 0:
            node_id, year = url[len('#year#'):].split('.')
            return [e for e in self.list_episodes_json(node_id) if e.get('air', '').startswith(year)]

        elif url.find("#episodes#") == 0:
            node_id, page_num, limit = url.split('#')[-1].split('.')
            return self.list_episodes_json(node_id, int(page_num), int(limit))


        elif url.find("/archiv/extra/vzdelavanie") != -1:
            self.base_url = self._get_url(True)
            return self.get_radio_archiv_plus()

        elif url.find("?radio=plus") != -1:
            self.base_url = self._get_url(True)
            return self.get_radio_archiv_plus_cast(url)

        elif url.find("?radio=vzdelanie_plus") != -1:
            self.base_url = self._get_url(True)
            return self.get_radio_archiv_plus_cast2(url)


        elif url.find("#extra_radio#") == 0:
            self.base_url = self._get_url(True)
            return self.get_radio_archiv_extra()

        elif url.find('ord=az') != -1 and url.find('l=') != -1:
            self.info('AZ listing: %s' % url)
            if url.find('&radio=1') == -1:
                return self.list_az(re.search(r'[?&]l=([^&]+)', url).group(1))
            else:
                self.base_url = self._get_url(True)
                return self.list_az_radio(util.request(self._fix_url_radio(url)))
            
        elif url.find('/archiv/extra/') != -1:
            self.base_url = self._get_url(True)
            return self.list_date_radio(util.request(self._fix_url_radio(url)))

        elif url.find('ord=dt') != -1 and url.find('date=') != -1:
            self.info('DATE listing: %s' % url)
            if url.find('&radio=1') == -1:
                return self.list_date_channels(re.search(r'date=([\d-]+)', url).group(1))
            else:
                self.base_url = self._get_url(True)
                return self.list_date_radio(util.request(self._fix_url_radio(url)))
        
        elif url.find('/json/') != -1:
            if url.find('snippet_archive_series_calendar.json'):
                if url.find('/radio/') == -1:
                    return self.list_episodes(util.json.loads(util.request(self._fix_url(url)))['snippets']['snippet-calendar-calendar'])
                else:
                    self.base_url = self._get_url(True)
                    return self.list_episodes(util.json.loads(util.request(self._fix_url_radio(url)))['snippets']['snippet-calendar-calendar'])

            else:
                self.error("unknown JSON listing request: %s"% url)
        else:
            self.info("EPISODE listing: %s" % url)
            if url.find('/radio/') == -1:
                m = re.search(r'/televizia/archiv/(?P<node>\d+)/(?P<program>\d+)', url)
                if m:
                    # stary kalendar (calendar modal) uz stvr.sk neposkytuje -- ponukame
                    # vyber roku/serie (tak ako na webe) a epizody citame z AJAX JSON API
                    return self.list_show(m.group('node'), m.group('program'))
                page = util.request(self._fix_url(url))
                self.data_web(page)
                return self.list_episodes(page)
            else:
                return self.list_episodes_radio(url.split('/radio/archiv/')[1].split('/')[0])


    def data_web(self, page):
        data_json = None
        fa = re.finditer(r'<script type="application\/ld\+json">(?P<data>.*?)<\/script>', page, re.IGNORECASE | re.DOTALL)
        for f in fa:
            self.info(f)
            try:
                data_json = json.loads(f['data'])
                self.info(data_json)
                if 'description' in data_json:
                    break
            except:
                self.info('preskakujem')
        return data_json

    def categories(self):
        result = []
        # self.info ('== categories ==')
        
        item = self.dir_item()
        item['title'] = '[B]Živé vysielanie[/B]'
        item['url'] = "#live#"
        result.append(item)

        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]TV:[/COLOR] A-Z[/B]'
        item['url'] = "#az#"
        result.append(item)
        
        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]TV:[/COLOR] Podľa dátumu[/B]'
        d = date.today()
        item['url'] = "#date#%d.%d" % (d.month, d.year)
        result.append(item)

        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]TV:[/COLOR] Podľa žánru[/B]'
        item['url'] = "#genre_list#"
        result.append(item)

        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]TV:[/COLOR] Odporúčané[/B]'
        item['url'] = "#recommended#"
        result.append(item)

        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]Rádio:[/COLOR] A-Z [/B]'
        item['url'] = "#az_radio#"
        result.append(item)

        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]Rádio:[/COLOR] Podľa dátumu[/B]'
        item['url'] = "#date_radio#%d.%d" % (d.month, d.year)
        result.append(item)

        item = self.dir_item()
        item['title'] = '[B][COLOR FFB2D4F5]Rádio:[/COLOR] Extra[/B]'
        item['url'] = "#extra_radio#%d.%d" % (d.month, d.year)
        result.append(item)
        
        return result

    def getInfoFromWeb(self, item):
        # vypadok jedneho kanala nesmie zhodit cele menu
        try:
            return self._live_info(item)
        except Exception as e:
            self.error('%s: %s' % (item['url'], e))
            return item

    def _live_info(self, item):
        channel_id = item['url'].split('.')[1]
        data = util.request(HOST + "/json/live5f.json?c=%s&b=mozilla&p=linux&v=47&f=1&d=1"%(channel_id))
        videodata = util.json.loads(data)['clip']
        # item['plot'] = videodata.get('title','')
        title = videodata.get('title','')
        if title != '':
            item['title'] += ':  ' + _live_title(title, videodata.get('timestart'), videodata.get('timestop'))
        item['plot'] = videodata.get('description','')
        if videodata.get('internet') == 'N':
            # namiesto vysielania ide v streame len upozornenie
            item['title'] = '[COLOR grey]%s - iba v TV[/COLOR]' % item['title']
            item['plot'] = 'Vysielanie nie je možné šíriť prostredníctvom internetu.\n%s' % (item['plot'] or '')
        item['img'] = videodata.get('image','')
        return item

    def get_list_radios(self):
        result = []
        self.info ('== get_list_radios ==')
        page = util.request(f'{HOST}/radio/radia')
        for m in re.finditer(RADIO_STATION_ITER_RE, page, re.IGNORECASE | re.DOTALL):
            item = self.video_item()
            item['title'] = m.group('title')
            item['url'] = m.group('url')
            # item['img'] = IMAGES + "rtvs_24.png"
            # self.info(item)
            self._filter(result, item)
        return result

    def get_radio_archiv_extra(self):
        result = []
        self.info ('== get_radio_archiv_extra ==')
        # self.info(page)
        page = util.request(f'{HOST}/radio/archiv/extra')
        page = util.substr(page, RADIO_EXTRA_START, RADIO_EXTRA_END)
        # self.info(page)
        for m in re.finditer(RADIO_EXTRA_ITER_RE, page, re.IGNORECASE | re.DOTALL):
            # item = self.video_item()
            item = self.dir_item()  
            item['title'] = m.group('title')
            item['url'] = HOST + m.group('url')
            item['plot'] = m.group('subtitle')
            item['menu'] = {'$30070':{'list':item['url'], 'action-type':'list'}}
            # self.info(item)
            self._filter(result, item)
        return result

    def get_radio_archiv_plus(self):
        result = []
        # self.info ('== get_radio_archiv_plus ==')
        # self.info(page)
        page = util.request(f'{HOST}/radio/archiv-plus')
        page = util.substr(page, RADIO_PLUS_START, RADIO_PLUS_END)
        # self.info(page)
        for m in re.finditer(RADIO_PLUS_ITER_RE, page, re.IGNORECASE | re.DOTALL):
            # item = self.video_item()
            item = self.dir_item()  
            item['title'] = m.group('title')
            item['url'] = HOST + m.group('url') + '?radio=plus'
            item['plot'] = m.group('popis')
            item['img'] = m.group('img')
            item['menu'] = {'$30070':{'list':item['url'], 'action-type':'list'}}
            # self.info(item)
            self._filter(result, item)
        return result

    def get_radio_archiv_plus_cast(self, url):
        result = []
        # self.info ('== get_radio_archiv_plus_cast ==')
        page = util.request(url)
        page2 = util.substr(page, RADIO_PLUS_START_CAST, RADIO_PLUS_END_CAST)
        if re.search(RADIO_PLUS_ITER_RE_CAST, page, re.IGNORECASE | re.DOTALL):
            for m in re.finditer(RADIO_PLUS_ITER_RE_CAST, page2, re.IGNORECASE | re.DOTALL):
                item = self.video_item()
                item['title'] = _fix_space(m.group('title'))
                item['url'] = m.group('url')                
                self._filter(result, item)
        else:
            page3 = util.substr(page, RADIO_PLUS_START_CAST2, RADIO_PLUS_END_CAST3)
            m = re.search(RADIO_PLUS_ITER_RE_CAST22, page3, re.IGNORECASE | re.DOTALL)
            _desc = None
            _img = None
            if m:
                _desc = _fix_chars(m.group('desc'))
                _img = m.group('img')

            for m in re.finditer(RADIO_PLUS_ITER_RE_CAST2, page2, re.IGNORECASE | re.DOTALL):
                item = self.dir_item()  
                if len(_fix_space(m.group('title'))) > len(m.group('title0')):
                    item['title'] = _fix_space(m.group('title'))
                else:
                    item['title'] = _fix_space(m.group('title0'))

                item['plot'] = _desc
                item['img'] = _img
                item['url'] = HOST + m.group('url')  + '?radio=vzdelanie_plus'
                self.info(item)
                self._filter(result, item)
        return result

    def get_radio_archiv_plus_cast2(self, url):
        result = []
        page = util.request(url)
        page = util.substr(page, RADIO_PLUS_START_CAST3, RADIO_PLUS_END_CAST3)
        for m in re.finditer(RADIO_PLUS_ITER_RE_CAST3, page, re.IGNORECASE | re.DOTALL):
            item = self.video_item()
            item['title'] = _fix_space(m.group('title'))
            item['plot'] = _fix_chars(m.group('desc'))
            item['img'] = m.group('img')
            item['url'] = m.group('url')
            self._filter(result, item)
        return result

    def live(self):
        result = []
        # self.info ('== live ==')

        item = self.video_item("live.1")
        item['title'] = "STV 1"
        item = self.getInfoFromWeb(item)
        result.append(item)

        item = self.video_item("live.2")
        item['title'] = "STV 2"
        item = self.getInfoFromWeb(item)
        result.append(item)

        item = self.video_item("live.3")
        item['title'] = "STV 24"
        # item['img'] = IMAGES + "rtvs_24.png"
        item = self.getInfoFromWeb(item)
        result.append(item)

        item = self.video_item("live.15")
        item['title'] = "STV Šport"
        item = self.getInfoFromWeb(item)
        result.append(item)        

        item = self.video_item("live.4")
        item['title'] = "STV Online"
        item = self.getInfoFromWeb(item)
        result.append(item)

        item = self.video_item("live.5")
        item['title'] = "STV NRSR"
        item = self.getInfoFromWeb(item)
        result.append(item)

        item = self.video_item("live.6")
        item['title'] = "LIVE STVR"
        item = self.getInfoFromWeb(item)
        result.append(item)

        # item = self.video_item("live.3")
        # item['title'] = "STV 3"
        # item = self.getInfoFromWeb(item)
        # result.append(item)

        result += self.get_list_radios()
        
        return result

    def az(self):
        # self.info ('== az ==')
        result = []
        item = self.dir_item()
        item['title'] = '0-9'
        item['url'] = '?l=9&ord=az'
        self._filter(result, item)
        for c in range(65, 91, 1):
            uchr = str(chr(c))
            item = self.dir_item()
            item['title'] = uchr
            item['url'] = '?l=%s&ord=az' % uchr.lower()
            self._filter(result, item)
        return result

    def genres(self):
        # self.info ('== genres ==')
        result = []
        for slug, label in GENRES:
            item = self.dir_item()
            item['title'] = label
            # base_params (t/node/sub pre /chunk/tv-archiv) sa este nepoznaju --
            # zistia sa az pri prvom nacitani stranky daneho zanru (list_genre)
            item['url'] = '#genre#%s|1|' % slug
            self._filter(result, item)
        return result

    def list_genre(self, slug, page_num=1, base_params=''):
        # self.info('== list_genre %s page=%s ==' % (slug, page_num))
        result = []
        if base_params:
            api_url = '%s/chunk/tv-archiv?%s&page=%d' % (HOST, base_params, page_num)
            sub = util.request(api_url)
        else:
            # 1. strana -- este nepozname 't'/'node'/'sub' pre /chunk/tv-archiv,
            # tie sa zistia zo samotnej stranky zanru
            page = util.request('%s/televizia/archiv/%s' % (HOST, slug))
            p = re.search(GENRE_CHUNK_PARAMS_RE, page, re.IGNORECASE)
            base_params = p.group('params').replace('&amp;', '&') if p else ''
            sub = util.substr(page, START_AZ, END_AZ)
            rows = re.search(GENRE_ROWS_ALL_RE, sub, re.IGNORECASE)
            # velke zanre by sa nacitavali prilis dlho, tie ostavaju po stranach
            if base_params and rows and int(rows.group('rows')) <= GENRE_MAX_ALL:
                try:
                    return self._list_all_shows('%s/chunk/tv-archiv?%s' % (HOST, base_params))
                except Exception as e:
                    self.error('zaner %s: %s' % (slug, e))

        for m in re.finditer(AZ_ITER_RE, sub, re.IGNORECASE | re.DOTALL):
            item = self.dir_item()
            item['title'] = util.decode_html(m.group('title'))
            item['img'] = self._fix_url(m.group('img'))
            item['url'] = m.group('url')
            self._filter(result, item)
        self._distinguish_shows(result)

        if base_params:
            rows = re.search(GENRE_ROWS_ALL_RE, sub, re.IGNORECASE)
            limit = re.search(GENRE_PAGE_LIMIT_RE, sub, re.IGNORECASE)
            total = int(rows.group('rows')) if rows else 0
            page_limit = int(limit.group('limit')) if limit else 20
            if page_num * page_limit < total:
                item = self.dir_item()
                item['type'] = 'next'
                item['url'] = '#genre#%s|%d|%s' % (slug, page_num + 1, base_params)
                result.append(item)
        return result

    def recommended(self):
        # tematicke vybery (napr. Vianoce) a relacie z bloku "Odporucame"
        page = util.request('%s/televizia/archiv' % HOST)
        genres = [name for _, name in GENRES]
        result = []
        shows = []
        for section in page.split('data-item-list-name="')[1:]:
            name = util.decode_html(section[:section.index('"')])
            if name == 'Odporúčame':
                for m in re.finditer(AZ_ITER_RE, section, re.IGNORECASE | re.DOTALL):
                    item = self.dir_item()
                    item['title'] = util.decode_html(m.group('title')).strip()
                    item['img'] = self._fix_url(m.group('img'))
                    item['url'] = m.group('url')
                    self._filter(shows, item)
                continue
            more = re.search(SECTION_MORE_RE, section)
            if name not in genres and more:
                item = self.dir_item()
                item['title'] = '[B]%s[/B]' % name
                item['url'] = '#genre#%s|1|' % more.group('slug')
                self._filter(result, item)
        return result + shows

    def search(self, keyword, start=0):
        self.sort = None  # poradie podla zhody
        tv, radio = [], []
        for offset in range(start, start + SEARCH_PAGE, SEARCH_BATCH):
            blocks = util.json.loads(util.request('%s/json/search/full?q=%s&o=%d' % (HOST, urllib.parse.quote(keyword), offset))).get('blocks') or {}
            more = 0
            for key, target in (('video_series', tv), ('audio_series', radio)):
                block = blocks.get(key) or {}
                more = max(more, int(block.get('more') or 0))
                for hit in block.get('hits') or []:
                    url = urllib.parse.urlparse(hit.get('latest_episode_uri') or hit['uri']).path
                    # relacie bez archivu (napr. /radio/program/...) sa nedaju otvorit
                    if hit.get('archive_unavailable') == '1' or not re.search(r'/archiv/\d+/\d+$', url) or url in [i['url'] for i in target]:
                        continue
                    item = self.dir_item()
                    item['title'] = util.decode_html(hit['name']).strip()
                    item['img'] = hit.get('thumbnail') or ''
                    item['plot'] = util.decode_html(hit.get('description') or '')
                    item['url'] = url
                    target.append(item)
            if not more:
                break
        for item in radio:
            item['title'] = '%sRádio:%s %s' % (COLOR_START, COLOR_END, item['title'])
        result = []
        for item in self._distinguish_shows(self._group_languages(tv)) + radio:
            self._filter(result, item)
        if more:
            item = self.dir_item()
            item['type'] = 'next'
            item['url'] = '#search#%d|%s' % (start + SEARCH_PAGE, keyword)
            result.append(item)
        return result

    def az_radio(self):
        # self.info ('== az_radio ==')
        result = []
        item = self.dir_item()
        item['title'] = '0-9'
        item['url'] = '?l=9&ord=az&radio=1'
        self._filter(result, item)
        for c in range(65, 91, 1):
            uchr = str(chr(c))
            item = self.dir_item()
            item['title'] = uchr
            item['url'] = '?l=%s&ord=az&radio=1' % uchr.lower()
            self._filter(result, item)
        return result

    def date(self, year, month):
        # self.info ('== date ==')
        result = []
        today = date.today()
        prev_month = month > 0 and month - 1 or 12
        prev_year = prev_month == 12 and year - 1 or year
        item = self.dir_item()
        item['type'] = 'prev'
        item['url'] = "#date#%d.%d" % (prev_month, prev_year)
        result.append(item)
        for d in calendar.LocaleTextCalendar().itermonthdates(year, month):
            if d.month != month:
                continue
            if d > today:
                break
            item = self.dir_item()
            #item['title'] = "%d.%d %d" % (d.day, d.month, d.year)
            item['title'] = _day_label(d, today)
            item['url'] = "?date=%d-%02d-%02d&ord=dt" % (d.year, d.month, d.day)
            self._filter(result, item)
        result.reverse()
        # self.info(result)
        return result

    def date_radio(self, year, month):
        # self.info ('== date_radio ==')
        result = []
        today = date.today()
        prev_month = month > 0 and month - 1 or 12
        prev_year = prev_month == 12 and year - 1 or year
        item = self.dir_item()
        item['type'] = 'prev'
        item['url'] = "#date_radio#%d.%d" % (prev_month, prev_year)
        result.append(item)
        for d in calendar.LocaleTextCalendar().itermonthdates(year, month):
            if d.month != month:
                continue
            if d > today:
                break
            item = self.dir_item()
            # item['title'] = "%d.%d %d" % (d.day, d.month, d.year)
            item['title'] = _day_label(d, today)
            item['url'] = "?date=%d-%02d-%02d&ord=dt&radio=1" % (d.year, d.month, d.day)
            self._filter(result, item)
        result.reverse()
        # self.info(result)
        return result

    def list_az(self, letter):
        # Web zoskupuje relacie podla zanru a dalsie donacitava pri rolovani, preto sa
        # nacitaju vsetky strany, vynechaju sa opakovania a zoznam sa zoradi podla nazvu
        self.info('== list_az %s ==' % letter)
        return self._list_all_shows(AZ_CHUNK_URL % letter)

    def _list_all_shows(self, chunk_url):
        # vsetky strany naraz, zoradene podla nazvu
        shows = {}
        for page_num in range(1, AZ_MAX_PAGES + 1):
            page = util.request('%s&page=%d&limit=48' % (chunk_url, page_num))
            found = False
            for m in re.finditer(AZ_ITER_RE, page, re.IGNORECASE | re.DOTALL):
                found = True
                node_id = m.group('url').split('/')[3]
                if node_id in shows:
                    continue
                item = self.dir_item()
                item['title'] = util.decode_html(m.group('title')).strip()
                item['img'] = self._fix_url(m.group('img'))
                item['url'] = m.group('url')
                shows[node_id] = item
            if not found:
                break
        self.sort = 'title'
        result = []
        for item in sorted(self._distinguish_shows(self._group_languages(shows.values())), key=lambda i: _sort_key(i['title'])):
            self._filter(result, item)
        return result

    def _group_languages(self, items):
        # jazykove verzie jednej relacie zluci do jednej polozky s podponukou jazykov
        result = []
        groups = {}
        for item in items:
            base, lang = _split_language(item['title'])
            if not lang:
                result.append(item)
                continue
            key = _sort_key(base)
            if key not in groups:
                groups[key] = []
                result.append(key)  # miesto prvej verzie, doplni sa nizsie
            groups[key].append((base, lang, item))
        for key, versions in groups.items():
            position = result.index(key)
            if len(versions) == 1:
                result[position] = versions[0][2]
                continue
            languages = {}
            for base, lang, item in versions:
                # ten isty jazyk moze mat viac poradov (rocniky) a rozny zapis (rusinsky/rusínsky)
                languages.setdefault(_sort_key(lang), [lang, []])[1].append(item['url'])
            item = self.dir_item()
            item['title'] = versions[0][0]
            item['img'] = versions[0][2]['img']
            item['url'] = '#languages#' + urllib.parse.quote(json.dumps(sorted(languages.values(), key=lambda l: _sort_key(l[0]))))
            result[position] = item
        return result

    def list_languages(self, languages):
        self.sort = 'title'
        result = []
        for lang, urls in languages:
            item = self.dir_item()
            item['title'] = lang
            item['url'] = urls[0] if len(urls) == 1 else '#shows#' + ','.join(urls)
            self._filter(result, item)
        return result

    def list_shows(self, urls):
        # spolocny zoznam epizod z viacerych poradov (rocnikov), od najnovsej
        episodes = {}
        for url in urls:
            node_id = url.split('/')[3]
            options = self._series_options(util.request(self._fix_url(url)))
            for item in self.list_episodes_json(options[0][0] if options else node_id):
                if item['type'] != 'next':
                    episodes.setdefault(item['url'].split('/')[-1], item)
        return sorted(episodes.values(), key=lambda i: i['air'], reverse=True)

    def _series_options(self, page):
        # vyber roka/serie na stranke poradu; prva polozka su "Vsetky serie"
        sel = re.search(SERIES_SELECT_RE, page, re.IGNORECASE | re.DOTALL)
        if not sel:
            return []
        return [(m.group('value'), _fix_space(m.group('label')))
                for m in re.finditer(SERIES_OPTION_RE, sel.group('options'), re.IGNORECASE | re.DOTALL)]

    def list_az_radio(self, page):
        # self.info ('== list_az_radio ==')
        self.sort = 'title'
        result = []
        page = util.substr(page, START_AZ_RADIO, END_AZ_RADIO)
        for m in re.finditer(AZ_ITER_RE_RADIO, page, re.IGNORECASE | re.DOTALL):
            item = self.dir_item()
           # self.info(m.group())
            semicolon = m.group('title').find(':')
            if semicolon != -1:
                item['title'] = m.group('title')[:semicolon].strip()
            else:
                item['title'] = m.group('title')
           # item['img'] = self._fix_url_radio(m.group('img'))
            item['url'] = m.group('url')
            self._filter(result, item)
        return result

    def list_date_channels(self, day):
        # vyber kanala pre dany den ('rrrr-mm-dd')
        programs = self._day_programs(day)
        channels = []
        for _, channel, _ in programs:
            if channel and channel not in channels:
                channels.append(channel)
        if not channels:
            return self.list_date(day, programs=programs)
        result = []
        for title, channel in [('Všetky kanály', '')] + [(c, c) for c in sorted(channels, key=_channel_order)]:
            count = sum(1 for p in programs if not channel or p[1] == channel)
            item = self.dir_item()
            item['title'] = '%s (%d)' % (title, count)
            item['url'] = '#day#%s|%s' % (day, channel)
            self._filter(result, item)
        return result

    def list_date(self, day, channel='', programs=None):
        self.info('== list_date %s %s ==' % (day, channel))
        self.sort = 'title'  # nazov sa zacina casom
        result = []
        for p, p_channel, end in programs or self._day_programs(day):
            if channel and p_channel != channel:
                continue
            time_range = p['air'][11:16] + (' - ' + end if end else '')
            item = self.video_item()
            item['title'] = '%s%s%s %s%s' % (COLOR_START, time_range, COLOR_END, p.get('name') or '', self._audiodesc_label(p))
            item['img'] = p.get('image', '')
            item['plot'] = '\n'.join(t for t in (p_channel, p.get('description') or p.get('synopsis')) if t)
            item['url'] = '/televizia/archiv/%s/%s' % (p.get('series'), p.get('ID'))
            item['menu'] = {'$30070': {'list': item['url'], 'action-type': 'list'}}
            self._filter(result, item)
        return result

    def _day_programs(self, day):
        # [(relacia, kanal, koniec)] podla zaciatku. Stranka archivu casy neobsahuje a cast relacii vynechava.
        data = util.json.loads(util.request('%s/json/tv/archiv?e=1&archive=1&p=1&l=1000&o=asc&d=%s' % (HOST, day)))
        try:
            schedule = self._tv_schedule(day)
        except Exception as e:
            self.error('program: %s' % e)
            schedule = {}
        return [(p,) + schedule.get(str(p.get('ID')), ('', '')) for p in data.get('program') or []]

    def _tv_schedule(self, day):
        # {id: (kanal, koniec)}; koniec je zaciatok dalsej relacie na tom istom kanali
        result = {}
        page = util.request('%s/televizia/program?date=%s' % (HOST, day))
        for column in page.split('data-tvp-column')[1:]:
            channel = re.search(r'<h2[^>]*>([^<]+)</h2>', column)
            channel = util.decode_html(channel.group(1)).strip() if channel else ''
            cards = re.findall(SCHEDULE_CARD_RE, column, re.DOTALL)
            for i, (program_id, _) in enumerate(cards):
                result[program_id] = (channel, cards[i + 1][1] if i + 1 < len(cards) else '')
        return result

    def _audiodesc_label(self, program):
        # udaj zo stvr.sk je orientacny: 'N' plati vzdy, pri 'Y' stopa niekedy chyba
        if self.show_audiodesc and program.get('audio_desc') == 'Y' and (program.get('air') or '') >= AUDIODESC_SINCE:
            return ' [AD]'
        return ''

    def list_date_radio(self, page):
        result = []
        # self.info ('== list_date_radio ==')
        # self.info(page)
        page2 = util.substr(page, '<li class=\"page-item active\">', '</nav>')
        page = util.substr(page, START_DATE_RADIO, END_DATE_RADIO)
        for m in re.finditer(DATE_ITER_RE_RADIO, page, re.IGNORECASE | re.DOTALL):
            item = self.video_item()
            #item['title'] = "%s (%s)" % (m.group('title'), m.group('date'))
            item['title'] = "%s%s%s %s" % (COLOR_START, _fix_date(m.group('date')), COLOR_END, m.group('title'))
            #item['img'] = self._fix_url_radio(m.group('img'))
            item['url'] = m.group('url') #+ '?radio=1'
            item['plot'] = m.group('series')
            item['menu'] = {'$30070':{'list':item['url'], 'action-type':'list'}}
            self._filter(result, item)
        if page2:
            prev_url = re.search('page-item active">.+?href=\"(?P<url>\/[^\"]+)\".+?title=\"(?P<title>[^\"]+)\"', page, re.IGNORECASE | re.DOTALL).group('url')
            
            # self.info('prev_url = ' + prev_url)
            item = self.dir_item()
            item['type'] = 'next'
            item['url'] = HOST + prev_url
            result.append(item)
        return result

    def list_episodes_json(self, node_id, page_num=1, limit=1000):
        # Stara "kalendar modal" stranka poradu (list_episodes) zanikla pri redesigne
        # stvr.sk (2026). Zoznam odvysielanych epizod sa teraz cita z tohto AJAX
        # JSON API, ktore pouziva aj samotna webova stranka (tlacidlo "Zobrazit
        # dalsie epizody"). node_id = prve cislo v URL poradu (/televizia/archiv/{node}/{program}).
        self.info('== list_episodes_json node=%s page=%s ==' % (node_id, page_num))
        self.sort = 'date'
        result = []
        api_url = '%s/json/tv/archiv?e=1&archive=1&p=%d&l=%d&o=desc&s=%s' % (HOST, page_num, limit, node_id)
        data = util.json.loads(util.request(api_url))
        programs = data.get('program', []) or []
        for p in programs:
            item = self.video_item()
            air = p.get('air', '') or ''
            item['air'] = air
            title = p.get('name') or ''
            if ' ' in air:
                date_part, time_part = air.split(' ', 1)
                y, mo, d = date_part.split('-')
                item['title'] = '%s (%s.%s.%s %s)' % (title, d, mo, y, time_part[:5])
            else:
                item['title'] = title
            item['title'] += self._audiodesc_label(p)
            item['img'] = p.get('image', '')
            # 'description' je popis konkretnej odvysielanej epizody (napr. kto su
            # hostia v danom diele), 'synopsis' je len vseobecny popis poradu ako
            # takeho (rovnaky pre kazdu epizodu) -- ak existuje konkretny, ma prednost
            item['plot'] = p.get('description') or p.get('synopsis') or ''
            item['url'] = '/televizia/archiv/%s/%s' % (node_id, p.get('ID'))
            item['menu'] = {'$30070': {'list': item['url'], 'action-type': 'list'}}
            self._filter(result, item)

        try:
            total = int(data.get('paging', {}).get('results', 0))
        except (TypeError, ValueError):
            total = 0
        if page_num * limit < total:
            item = self.dir_item()
            item['type'] = 'next'
            item['url'] = '#episodes#%s.%d.%d' % (node_id, page_num + 1, limit)
            self.sort = None  # neuplny zoznam
            result.append(item)
        return result

    def list_episodes_radio(self, series_id, year=None, month=None):
        # Epizody relacie za RADIO_MONTHS mesiacov dozadu od year/month. Ak nie su zadane,
        # zacina sa mesiacom poslednej epizody, ten ukazuje stranka relacie.
        page = util.request(self._fix_url_radio('/radio/archiv/%s' % series_id))
        show = self.list_episode(page)
        perex = re.search(RADIO_PEREX_RE, page, re.DOTALL)
        plot = _fix_space(_fix_chars(util.decode_html(perex.group('plot')))) if perex else ''
        if year is None:
            prev = re.search(RADIO_CALENDAR_PREV_RE, page)
            if not prev:
                return []
            year, month = int(prev.group('year')), int(prev.group('month')) + 1

        # poradove cislo mesiaca, aby sa dalo pocitat cez hranicu roka
        last = year * 12 + month - 1
        for _ in range(RADIO_MAX_WINDOWS):
            episodes = self._radio_episodes(series_id, range(last, last - RADIO_MONTHS, -1))
            last -= RADIO_MONTHS
            if episodes or last < RADIO_OLDEST_YEAR * 12:
                break  # inak ide o prestavku vo vysielani, hlada sa dalej

        result = []
        for url, (y, m, d) in sorted(episodes.items(), key=lambda e: e[1], reverse=True):
            item = self.video_item()
            item['title'] = '%s (%02d.%02d.%d)' % (show['title'], d, m, y)
            item['plot'] = plot
            item['url'] = url
            self._filter(result, item)
        if last >= RADIO_OLDEST_YEAR * 12:
            y, m = divmod(last, 12)
            item = self.dir_item()
            item['type'] = 'prev'
            item['url'] = '#episodes_radio#%s.%d.%d' % (series_id, y, m + 1)
            self._filter(result, item)
        return result

    def _radio_episodes(self, series_id, months):
        # {url: (rok, mesiac, den)}; months su poradove cisla mesiacov (rok * 12 + mesiac - 1)
        def parse(data, y, m):
            calendar_html = util.json.loads(data)['snippets']['snippet-calendar-calendar']
            return {e.group('url'): (y, m, int(e.group('day'))) for e in re.finditer(RADIO_CALENDAR_DAY_RE, calendar_html)}

        missing = {(n // 12, n % 12 + 1): RADIO_CALENDAR_URL % (series_id, n // 12, n % 12 + 1) for n in months}
        episodes = {}
        for data, args in self._request_parallel([[url, key] for key, url in missing.items()]):
            try:
                episodes.update(parse(data, *args[0]))
                del missing[args[0]]
            except (ValueError, KeyError, TypeError) as e:
                self.error('kalendar %s: %s' % (args[0], e))
        # co pri subeznom nacitani zlyhalo, skusi sa znova; dalsia chyba uz zoznam nezobrazi neuplny
        for key, url in missing.items():
            episodes.update(parse(util.request(url), *key))
        return episodes

    def list_show(self, node_id, program_id=None):
        # Stranka poradu ponuka vyber "Vsetky serie" / konkretny rok -- kazda
        # opcia ma svoje vlastne 's' id pre /json/tv/archiv (rocne id maju
        # vsetky epizody daneho roka, zvycajne pod limitom 1000 v jednom volani).
        self.info('== list_show node=%s program=%s ==' % (node_id, program_id))
        result = []
        page_url = '%s/televizia/archiv/%s/%s' % (HOST, node_id, program_id or '')
        page = util.request(page_url)
        options = self._series_options(page)

        if not options:
            # nenasiel sa vyber roka (napr. porad s jedinou epizodou) -- rovno zoznam
            return self.list_episodes_json(node_id, 1)

        if len(options) <= 2:
            # len "Vsetky serie" (bez rokov), alebo "Vsetky serie" + 1 rok -- oba
            # by aj tak vypisali to iste, takze netreba ponukat vyber, rovno epizody
            value = options[-1][0]
            return self.list_episodes_json(value, 1)

        labels = [label for _, label in options]
        if len(set(labels)) < len(labels):
            # serie maju rovnaky nazov, nedali by sa rozoznat
            all_id = options[0][0]
            info = self._series_info([all_id])
            if info and info[all_id][0] <= 1000:
                return self.list_years(all_id, labels[0])
            info = self._series_info([value for value, label in options if labels.count(label) > 1])
            options = [(value, '%s (%d ep., posledná %s)' % ((label,) + info[value]) if value in info else label)
                       for value, label in options]

        for value, label in options:
            item = self.dir_item()
            item['title'] = label
            item['url'] = '#episodes#%s.1.1000' % value
            self._filter(result, item)
        return result

    def _distinguish_shows(self, items):
        # rozne relacie s rovnakym nazvom odlisi rokom (pripadne datumom) poslednej epizody
        groups = {}
        for item in items:
            if item['url'].startswith('/televizia/archiv/'):
                groups.setdefault(_sort_key(item['title']), []).append((item['url'].split('/')[3], item))
        groups = [g for g in groups.values() if len(g) > 1]
        info = self._series_info([node_id for g in groups for node_id, _ in g]) if groups else {}
        for group in groups:
            last = [info[node_id][1].split(' ')[0] for node_id, _ in group if node_id in info]
            years = {day[-4:] for day in last}
            for node_id, item in group:
                if node_id in info:
                    day = info[node_id][1].split(' ')[0]
                    item['title'] += ' (%s)' % (day[-4:] if len(years) == len(group) else day)
        return items

    def _series_info(self, series):
        # {id serie: (pocet epizod, datum a cas poslednej)}
        url = '%s/json/tv/archiv?e=1&archive=1&p=1&l=1&o=desc&s=%s'
        result = {}
        for data, args in self._request_parallel([[url % (HOST, i), i] for i in series]):
            try:
                data = util.json.loads(data)
                day, time = data['program'][0]['air'].split(' ')
                result[args[0]] = (int(data['paging']['results']), '%s %s' % ('.'.join(reversed(day.split('-'))), time[:5]))
            except (ValueError, KeyError, IndexError, TypeError) as e:
                self.error('seria %s: %s' % (args[0], e))
        return result

    def list_years(self, node_id, all_label):
        episodes = self.list_episodes_json(node_id)
        self.sort = None
        result = []
        for year in [''] + sorted({e['air'][:4] for e in episodes}, reverse=True):
            item = self.dir_item()
            item['title'] = year or all_label
            item['url'] = '#year#%s.%s' % (node_id, year)
            self._filter(result, item)
        return result

    def list_episodes(self, page):
        result = []
        episodes = []
        # self.info ('== list_episodes ==')

        data_json = None
        page = util.substr(page, START_LISTING, END_LISTING)
        current_date = to_unicode(re.search(LISTING_DATE_RE, page, re.IGNORECASE | re.DOTALL).group('date'))
        self.info("<list_episodes> current_date: %s" % current_date)
        prev_url = re.search(LISTING_PAGER_RE, page, re.IGNORECASE | re.DOTALL).group('prevurl')
        prev_url = re.sub('&amp;', '&', prev_url)
        self.info("<list_episodes> prev_url: %s" % prev_url)
        if prev_url.find('_radio_') == -1:
            for m in re.finditer(LISTING_ITER_RE, page, re.IGNORECASE | re.DOTALL):
                episodes.append([self._fix_url(re.sub('&amp;', '&', m.group('url'))), m])
        else:
             for m in re.finditer(LISTING_ITER_RE, page, re.IGNORECASE | re.DOTALL):
                episodes.append([self._fix_url_radio(re.sub('&amp;', '&', m.group('url'))), m])

        self.info("<list_episodes> found %d episodes" % len(episodes))
        res = self._request_parallel(episodes)
        for p, m in res:
            m = m[0]
            dnum = to_unicode(m.group('daynum'))
            item = self.list_episode(p)
            item['url'] = re.sub('&amp;', '&', m.group('url'))
            if not data_json:
                data_json = self.data_web(util.request(self._fix_url(item['url'])))
            
            if data_json:
                item['title'] = "%s (%s. %s)" % (item['title'] or data_json['name'], dnum, current_date)
            else:
                item['title'] = "%s (%s. %s)" % (item['title'], dnum, current_date)
            item['date'] = dnum

            if data_json:
                item['img'] = data_json.get('thumbnailUrl', '')
                item['plot'] = data_json.   get('description', '')
            self._filter(result, item)
        result.sort(key=lambda x:int(x['date']), reverse=True)
        item = self.dir_item()
        item['type'] = 'prev'
        item['url'] = prev_url
        self._filter(result, item)
        return result

    def list_episode(self, page):
        item = self.video_item()
        episode = re.search(EPISODE_RE, page, re.DOTALL)
        if episode:
            item['title'] = to_unicode(episode.group('title').strip())
            if episode.group('plot'):
                item['plot'] = to_unicode(episode.group('plot').strip())
        return item

    def resolve(self, item, captcha_cb=None, select_cb=None):
        result = []
        self.info(' == resolve ==')
        self.info ( item )

        _item = item
        item = item.copy()
        if item['url'].startswith('live.'):
            channel_id = item['url'].split('.')[1]
            data = util.request(f"{HOST}/json/live5f.json?c=%s&b=mozilla&p=linux&v=47&f=1&d=1"%(channel_id))
            videodata = util.json.loads(data)['clip']
            url = videodata['sources'][0]['src']
            url = ''.join(url.split()) # remove whitespace \n from URL
            #process m3u8 playlist
            for stream in get_streams_from_manifest_url(url):
                item = self.video_item()
                item['title'] = videodata.get('title','')
                item['url'] = stream['url']
                item['quality'] = stream['quality']
                # item['img'] = videodata.get('image','')
                item['img'] = videodata.get('image', _item.get('img', ''))
                result.append(item)

        elif item['url'].find('/player/') != -1 or item['url'].endswith('/player'):
            if '/' == item['url'][-1]:
                _url = item['url'][:-1]
            else:
                _url = item['url']
            _url = _url.replace('.rtvs', '.stvr')
            data = util.request('https:' + _url)
            url = re.search('src: "(?P<url>[^\"]+)', data, re.IGNORECASE | re.DOTALL).group('url')
            item['url'] = url
            item['type'] = 'audio/mp3'
            result.append(item)
        
        elif item['url'].find('/embed/audio/') != -1:
                audio_id = item['url'].split('/')[-1]
                # item['url'] = 'http://www.rtvs.sk/json/audio5f.json?id=' + url
                audiodata = util.json.loads(util.request(f"{HOST}/json/audio5f.json?id=" + audio_id))
                for v in audiodata['playlist'][0]['sources']:
                    url =  v['src']
                    if '.mp3' in url:                    
                        item['title'] = audiodata.get('title','')
                        item['surl'] = item['title']
                        item['url'] = url
                        item['type'] = v['type']
                        result.append(item)


        elif item['url'].find('/radio/') != -1:
            audio_id = item['url'].split('/')[-1]
            audio_id0 = item['url'].split('/')[-2]
            self.info("<resolve> audioid: %s" % audio_id)
            embed_data = util.request(f"{HOST}/embed/radio/archive/%s/%s"%(audio_id0, audio_id))
            audio_id = re.search('audio5f\.json\?id=(?P<id>[^\"]+)', embed_data, re.IGNORECASE | re.DOTALL).group('id')
            audiodata = util.json.loads(util.request(f"{HOST}/json/audio5f.json?id=" + audio_id))
            for v in audiodata['playlist'][0]['sources']:
                url =  v['src']
                if '.mp3' in url:                    
                    item['title'] = audiodata.get('title','')
                    item['surl'] = item['title']
                    item['url'] = url
                    item['type'] = v['type']
                    result.append(item)
                    # self.info(item)
        else:
            video_id = item['url'].split('/')[-1]
            self.info("<resolve> videoid: %s" % video_id)
            videodata = util.json.loads(util.request(f"{HOST}/json/archive5f.json?id=" + video_id))
            tracks = (videodata['clip'].get('subtitles') or {}).get('tracks') or []
            subs = next((t['src'] for t in tracks if t.get('src')), '')
            for v in videodata['clip']['sources']:
                url =  v['src']
                if '.m3u8' in url:
                    #process m3u8 playlist
                    for stream in get_streams_from_manifest_url(url):
                        item = self.video_item()
                        item['title'] = videodata.get('title','')
                        item['surl'] = item['title']
                        item['url'] = stream['url']
                        item['quality'] = stream['quality']
                        item['subs'] = subs
                        item['manifest_url'] = stream.get('manifest_url')
                        result.append(item)

        self.info("<resolve> playlist: %d items" % len(result))
        map(self.info, ["<resolve> item(%d): title= '%s', url= '%s'" % (i, it['title'], it['url']) for i, it in enumerate(result)])
        if len(result) > 0 and select_cb:
            return select_cb(result)
        return result

    def _request_parallel(self, requests):
        def fetch(req, *args):
            return util.request(req), args
        pages = []
        q = util.run_parallel_in_threads(fetch, requests)
        while True:
            try:
                page, args = q.get_nowait()
            except:
                break
            pages.append([page, args])
        return pages

  
