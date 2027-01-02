import html as html_lib
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qs, urljoin, urlparse

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

# ---------------------------------------------------------------------------
# Discovery Seeds: Heavy Toronto / GTA & Canada + Broader North America
# Format: (query, default_sport, seed_partner_type, seed_partner_role)
# seed_partner_type is a hint ('pro_candidate', 'sports_org', or '' for auto)
# ---------------------------------------------------------------------------

YOUTUBE_SPORTS_SEEDS: List[Tuple[str, str, str, str]] = [
    # Basketball
    ("toronto pickup basketball runs", "Basketball", "pro_candidate", "Pickup Organizer"),
    ("basketball skills trainer canada", "Basketball", "pro_candidate", "Coach / Trainer"),
    ("streetball pickup basketball vlog", "Basketball", "pro_candidate", "Sports Creator / Athlete"),
    ("basketball shooting workouts drills coach", "Basketball", "pro_candidate", "Coach / Trainer"),
    ("university basketball vlog training canada", "Basketball", "pro_candidate", "University Leader"),
    ("toronto basketball rec league mens", "Basketball", "sports_org", "Rec League"),
    # Soccer
    ("toronto pickup soccer futsal", "Soccer", "pro_candidate", "Pickup Organizer"),
    ("soccer training footwork drills creator", "Soccer", "pro_candidate", "Coach / Trainer"),
    ("indoor soccer league toronto ontario", "Soccer", "sports_org", "Rec League"),
    ("adult rec soccer vlog canada", "Soccer", "pro_candidate", "Sports Creator / Athlete"),
    ("7v7 soccer tournament highlights coach", "Soccer", "pro_candidate", "Sports Creator / Athlete"),
    # Volleyball
    ("toronto beach volleyball league ashbridges", "Volleyball", "sports_org", "Rec League"),
    ("volleyball coaching drills jump serve", "Volleyball", "pro_candidate", "Coach / Trainer"),
    ("pickup indoor volleyball vlog canada", "Volleyball", "pro_candidate", "Pickup Organizer"),
    ("coed volleyball tournament vlog", "Volleyball", "pro_candidate", "Sports Creator / Athlete"),
    # Pickleball
    ("toronto pickleball club open play", "Pickleball", "sports_org", "Sports Club / Run Club"),
    ("pickleball tips drills coach creator", "Pickleball", "pro_candidate", "Coach / Trainer"),
    # Tennis
    ("tennis lessons forehand footwork canada", "Tennis", "pro_candidate", "Coach / Trainer"),
    ("toronto tennis club padel social", "Tennis", "sports_org", "Sports Club / Run Club"),
    ("college tennis vlog match play", "Tennis", "pro_candidate", "University Leader"),
    # Badminton
    ("toronto badminton club drop in", "Badminton", "sports_org", "Sports Club / Run Club"),
    ("badminton coaching footwork drills canada", "Badminton", "pro_candidate", "Coach / Trainer"),
    # Table Tennis/ Pingpong
    ("table tennis coaching drills canada", "Table Tennis/ Pingpong", "pro_candidate", "Coach / Trainer"),
    ("toronto table tennis ping pong club", "Table Tennis/ Pingpong", "sports_org", "Sports Club / Run Club"),
    # American Football
    ("toronto flag football league", "American Football", "sports_org", "Rec League"),
    ("flag football quarterback route running drills", "American Football", "pro_candidate", "Coach / Trainer"),
    ("american football skills coach canada", "American Football", "pro_candidate", "Coach / Trainer"),
    # Hockey/Field Hockey
    ("toronto shinny beer league hockey", "Hockey/Field Hockey", "pro_candidate", "Pickup Organizer"),
    ("hockey skating skills coach canada", "Hockey/Field Hockey", "pro_candidate", "Coach / Trainer"),
    ("adult hockey league ontario", "Hockey/Field Hockey", "sports_org", "Rec League"),
    ("ball hockey dek hockey canada", "Hockey/Field Hockey", "pro_candidate", "Sports Creator / Athlete"),
    ("college hockey training vlog", "Hockey/Field Hockey", "pro_candidate", "University Leader"),
    ("field hockey drills coach canada", "Hockey/Field Hockey", "pro_candidate", "Coach / Trainer"),
    # Running/ Track and Field
    ("toronto run club social running", "Running/ Track and Field", "sports_org", "Sports Club / Run Club"),
    ("canada marathon running vlog training", "Running/ Track and Field", "pro_candidate", "Sports Creator / Athlete"),
    ("vancouver montreal run club marathon", "Running/ Track and Field", "pro_candidate", "Sports Creator / Athlete"),
    ("trail running track workout coach", "Running/ Track and Field", "pro_candidate", "Coach / Trainer"),
    ("run crew community organizer vlog", "Running/ Track and Field", "pro_candidate", "Pickup Organizer"),
    ("track and field sprinting coach canada", "Running/ Track and Field", "pro_candidate", "Coach / Trainer"),
    # Cycling
    ("toronto cycling club group ride", "Cycling", "sports_org", "Sports Club / Run Club"),
    ("road gravel cycling vlog canada", "Cycling", "pro_candidate", "Sports Creator / Athlete"),
    ("mountain biking mtb trails ontario", "Cycling", "pro_candidate", "Sports Creator / Athlete"),
    # Swimming
    ("swimming coaching freestyle drills canada", "Swimming", "pro_candidate", "Coach / Trainer"),
    ("toronto masters swim club open water", "Swimming", "sports_org", "Sports Club / Run Club"),
    # Rock Climbing/ Bouldering
    ("toronto bouldering rock climbing gym", "Rock Climbing/ Bouldering", "sports_org", "Gym / Training Facility"),
    ("indoor bouldering climbing vlog canada", "Rock Climbing/ Bouldering", "pro_candidate", "Sports Creator / Athlete"),
    # Dancing
    ("toronto salsa bachata dance studio", "Dancing", "sports_org", "Gym / Training Facility"),
    ("hip hop dance choreography tutorial toronto", "Dancing", "pro_candidate", "Coach / Trainer"),
    # Baseball/Softball
    ("toronto slowpitch softball league", "Baseball/Softball", "sports_org", "Rec League"),
    ("baseball hitting pitching coach drills", "Baseball/Softball", "pro_candidate", "Coach / Trainer"),
    ("baseball vlog training canada", "Baseball/Softball", "pro_candidate", "Sports Creator / Athlete"),
    ("slowpitch softball swing tips", "Baseball/Softball", "pro_candidate", "Sports Creator / Athlete"),
    # Golf
    ("toronto golf vlog indoor simulator", "Golf", "pro_candidate", "Sports Creator / Athlete"),
    ("golf swing coach lessons canada", "Golf", "pro_candidate", "Coach / Trainer"),
    ("canada golf course vlog scramble", "Golf", "pro_candidate", "Sports Creator / Athlete"),
    ("short game putting drills golf instruction", "Golf", "pro_candidate", "Coach / Trainer"),
    # Hyrox/Crossfit
    ("toronto hyrox hybrid athlete training", "Hyrox/Crossfit", "pro_candidate", "Sports Creator / Athlete"),
    ("toronto crossfit bootcamp fitness club", "Hyrox/Crossfit", "sports_org", "Gym / Training Facility"),
    # Weightlifting
    ("powerlifting weightlifting coach canada", "Weightlifting", "pro_candidate", "Coach / Trainer"),
    ("calisthenics outdoor workout coach canada", "Weightlifting", "pro_candidate", "Coach / Trainer"),
    ("strength training bodybuilding gym toronto", "Weightlifting", "pro_candidate", "Sports Creator / Athlete"),
    # Yoga/ Pilates
    ("toronto yoga studio vinyasa flow", "Yoga/ Pilates", "sports_org", "Gym / Training Facility"),
    ("reformer pilates instructor workout canada", "Yoga/ Pilates", "pro_candidate", "Coach / Trainer"),
    # Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)
    ("toronto boxing muay thai gym sparring", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "sports_org", "Gym / Training Facility"),
    ("bjj jiu jitsu coach breakdowns canada", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "pro_candidate", "Coach / Trainer"),
    ("boxing heavy bag footwork drills coach", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "pro_candidate", "Coach / Trainer"),
    ("mma wrestling training vlog", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "pro_candidate", "Sports Creator / Athlete"),
    # Multi-Sport & Rec Leagues
    ("toronto ultimate frisbee club", "Multi-Sport & Rec Leagues", "sports_org", "Sports Club / Run Club"),
    ("rugby training fitness canada", "Multi-Sport & Rec Leagues", "pro_candidate", "Sports Creator / Athlete"),
    ("toronto sport and social rec league", "Multi-Sport & Rec Leagues", "sports_org", "Rec League"),
    ("university intramurals campus recreation canada", "Multi-Sport & Rec Leagues", "sports_org", "University Network"),
    ("canadian university student athlete vlog", "Multi-Sport & Rec Leagues", "pro_candidate", "University Leader"),
    ("adult rec league dodgeball kickball", "Multi-Sport & Rec Leagues", "sports_org", "Rec League"),
]

MEETUP_SEARCH_SEEDS: List[Tuple[str, str, str]] = [
    ("basketball", "ca--on--Toronto", "Basketball"),
    ("soccer", "ca--on--Toronto", "Soccer"),
    ("volleyball", "ca--on--Toronto", "Volleyball"),
    ("pickleball", "ca--on--Toronto", "Pickleball"),
    ("tennis", "ca--on--Toronto", "Tennis"),
    ("badminton", "ca--on--Toronto", "Badminton"),
    ("table tennis", "ca--on--Toronto", "Table Tennis/ Pingpong"),
    ("running", "ca--on--Toronto", "Running/ Track and Field"),
    ("cycling", "ca--on--Toronto", "Cycling"),
    ("swimming", "ca--on--Toronto", "Swimming"),
    ("bouldering climbing", "ca--on--Toronto", "Rock Climbing/ Bouldering"),
    ("salsa dancing", "ca--on--Toronto", "Dancing"),
    ("yoga pilates", "ca--on--Toronto", "Yoga/ Pilates"),
    ("ultimate frisbee", "ca--on--Toronto", "Multi-Sport & Rec Leagues"),
    ("flag football", "ca--on--Toronto", "American Football"),
    ("hockey", "ca--on--Toronto", "Hockey/Field Hockey"),
    ("softball", "ca--on--Toronto", "Baseball/Softball"),
    ("golf", "ca--on--Toronto", "Golf"),
    ("hyrox crossfit bootcamp", "ca--on--Toronto", "Hyrox/Crossfit"),
    ("weightlifting strength", "ca--on--Toronto", "Weightlifting"),
    ("sports pickup", "ca--on--Toronto", "Multi-Sport & Rec Leagues"),
    ("sports", "ca--on--Mississauga", "Multi-Sport & Rec Leagues"),
    ("sports", "ca--on--Ottawa", "Multi-Sport & Rec Leagues"),
    ("sports", "ca--bc--Vancouver", "Multi-Sport & Rec Leagues"),
    ("sports", "ca--ab--Calgary", "Multi-Sport & Rec Leagues"),
    ("running", "ca--qc--Montreal", "Running/ Track and Field"),
]

BLUESKY_SEARCH_SEEDS: List[Tuple[str, str, str]] = [
    ("toronto basketball coach trainer", "Basketball", "pro_candidate"),
    ("toronto run club crew", "Running/ Track and Field", "sports_org"),
    ("pickleball coach club canada", "Pickleball", "pro_candidate"),
    ("toronto soccer futsal club", "Soccer", "pro_candidate"),
    ("volleyball club league canada", "Volleyball", "sports_org"),
    ("boxing coach bjj gym toronto", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "pro_candidate"),
    ("hyrox crossfit personal trainer canada", "Hyrox/Crossfit", "pro_candidate"),
    ("golf swing coach instructor canada", "Golf", "pro_candidate"),
    ("hockey skills skating coach canada", "Hockey/Field Hockey", "pro_candidate"),
    ("cycling club bike coach canada", "Cycling", "sports_org"),
    ("bouldering climbing gym canada", "Rock Climbing/ Bouldering", "sports_org"),
    ("swim club coach masters canada", "Swimming", "sports_org"),
    ("yoga pilates instructor toronto", "Yoga/ Pilates", "pro_candidate"),
    ("toronto rec league sports club", "Multi-Sport & Rec Leagues", "sports_org"),
]

EVENTBRITE_TORONTO_SEEDS: List[Tuple[str, str]] = [
    ("basketball", "Basketball"),
    ("soccer", "Soccer"),
    ("volleyball", "Volleyball"),
    ("pickleball", "Pickleball"),
    ("tennis", "Tennis"),
    ("badminton", "Badminton"),
    ("table-tennis", "Table Tennis/ Pingpong"),
    ("running", "Running/ Track and Field"),
    ("cycling", "Cycling"),
    ("swimming", "Swimming"),
    ("rock-climbing", "Rock Climbing/ Bouldering"),
    ("dance", "Dancing"),
    ("yoga", "Yoga/ Pilates"),
    ("flag-football", "American Football"),
    ("hockey", "Hockey/Field Hockey"),
    ("softball", "Baseball/Softball"),
    ("golf", "Golf"),
    ("fitness", "Hyrox/Crossfit"),
    ("martial-arts", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)"),
    ("sports-and-fitness--events", "Multi-Sport & Rec Leagues"),
]

TORONTO_SOCIAL_WEB_SEEDS: List[Tuple[str, str, str, str]] = [
    ('site:instagram.com "Toronto" basketball trainer OR coach OR pickup', "instagram", "Basketball", "pro_candidate"),
    ('site:instagram.com "Toronto" soccer trainer OR futsal OR pickup', "instagram", "Soccer", "pro_candidate"),
    ('site:instagram.com "Toronto" volleyball pickup OR coach OR club', "instagram", "Volleyball", "pro_candidate"),
    ('site:instagram.com "Toronto" pickleball coach OR open play OR club', "instagram", "Pickleball", "pro_candidate"),
    ('site:instagram.com "Toronto" tennis coach OR instructor', "instagram", "Tennis", "pro_candidate"),
    ('site:instagram.com "Toronto" badminton club OR coach', "instagram", "Badminton", "sports_org"),
    ('site:instagram.com "Toronto" "table tennis" OR "ping pong" club', "instagram", "Table Tennis/ Pingpong", "sports_org"),
    ('site:instagram.com "Toronto" "run club" OR "run crew" OR "running club"', "instagram", "Running/ Track and Field", "sports_org"),
    ('site:instagram.com "Toronto" running coach OR marathon trainer', "instagram", "Running/ Track and Field", "pro_candidate"),
    ('site:instagram.com "Toronto" "cycling club" OR "bike club" group ride', "instagram", "Cycling", "sports_org"),
    ('site:instagram.com "Toronto" "swim club" OR "masters swimming" OR swim coach', "instagram", "Swimming", "sports_org"),
    ('site:instagram.com "Toronto" bouldering OR "climbing gym"', "instagram", "Rock Climbing/ Bouldering", "sports_org"),
    ('site:instagram.com "Toronto" "dance studio" salsa OR bachata OR hip hop', "instagram", "Dancing", "sports_org"),
    ('site:instagram.com "Toronto" yoga studio OR reformer pilates', "instagram", "Yoga/ Pilates", "sports_org"),
    ('site:instagram.com "Toronto" hockey skills coach OR power skating OR shinny', "instagram", "Hockey/Field Hockey", "pro_candidate"),
    ('site:instagram.com "Toronto" flag football league OR coach', "instagram", "American Football", "sports_org"),
    ('site:instagram.com "Toronto" ultimate frisbee club OR league', "instagram", "Multi-Sport & Rec Leagues", "sports_org"),
    ('site:instagram.com "Toronto" baseball trainer OR hitting coach OR slowpitch', "instagram", "Baseball/Softball", "pro_candidate"),
    ('site:instagram.com "Toronto" golf coach OR golf instructor', "instagram", "Golf", "pro_candidate"),
    ('site:instagram.com "Toronto" hyrox OR crossfit coach', "instagram", "Hyrox/Crossfit", "pro_candidate"),
    ('site:instagram.com "Toronto" powerlifting OR weightlifting OR strength coach', "instagram", "Weightlifting", "pro_candidate"),
    ('site:instagram.com "Toronto" boxing coach OR bjj OR muay thai', "instagram", "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "pro_candidate"),
    ('site:tiktok.com "Toronto" basketball trainer OR pickup hoops', "tiktok", "Basketball", "pro_candidate"),
    ('site:tiktok.com "Toronto" run club OR marathon running', "tiktok", "Running/ Track and Field", "pro_candidate"),
    ('site:tiktok.com "Toronto" pickleball OR tennis OR volleyball', "tiktok", "Pickleball", "pro_candidate"),
    ('site:tiktok.com "Toronto" bouldering OR cycling OR pilates OR hyrox', "tiktok", "Hyrox/Crossfit", "pro_candidate"),
]

# Curated real public Toronto/GTA & Canadian Sports Organizations, Clubs & University Networks
# Each entry is live-crawled on HTTP (no synthetic or hardcoded contact fields).
CURATED_CANADIAN_ORG_SEEDS: List[Dict[str, str]] = [
    # Multi-Sport & Rec Leagues
    {"name": "JAM Sports Toronto", "url": "https://toronto.jamsports.com", "sport": "Multi-Sport & Rec Leagues", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    {"name": "XTSC (Toronto Sport & Social)", "url": "https://www.xtsc.ca", "sport": "Multi-Sport & Rec Leagues", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    {"name": "Ottawa Sport & Social Club", "url": "https://ottawasportandsocialclub.ca", "sport": "Multi-Sport & Rec Leagues", "role": "Rec League", "city": "Ottawa", "prov": "Ontario"},
    {"name": "Calgary Sport & Social Club", "url": "https://www.calgarysportsclub.com", "sport": "Multi-Sport & Rec Leagues", "role": "Rec League", "city": "Calgary", "prov": "Alberta"},
    {"name": "Edmonton Sport & Social Club", "url": "https://www.edmontonsportsclub.com", "sport": "Multi-Sport & Rec Leagues", "role": "Rec League", "city": "Edmonton", "prov": "Alberta"},
    {"name": "Urban Rec Vancouver", "url": "https://www.urbanrec.ca", "sport": "Multi-Sport & Rec Leagues", "role": "Rec League", "city": "Vancouver", "prov": "British Columbia"},
    {"name": "UofT Sport & Rec", "url": "https://kpe.utoronto.ca", "sport": "Multi-Sport & Rec Leagues", "role": "University Network", "city": "Toronto", "prov": "Ontario"},
    {"name": "TMU Recreation (Toronto Metropolitan University)", "url": "https://www.torontomu.ca/recreation", "sport": "Multi-Sport & Rec Leagues", "role": "University Network", "city": "Toronto", "prov": "Ontario"},
    {"name": "York University Lions Athletics & Rec", "url": "https://yorkulions.ca", "sport": "Multi-Sport & Rec Leagues", "role": "University Network", "city": "Toronto", "prov": "Ontario"},
    {"name": "Waterloo Warriors Athletics & Rec", "url": "https://athletics.uwaterloo.ca", "sport": "Multi-Sport & Rec Leagues", "role": "University Network", "city": "Waterloo", "prov": "Ontario"},
    {"name": "Toronto Ultimate Club", "url": "https://www.tuc.org", "sport": "Multi-Sport & Rec Leagues", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Toronto Nomads Rugby", "url": "https://www.torontonomads.com", "sport": "Multi-Sport & Rec Leagues", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    # Basketball
    {"name": "Ontario Basketball", "url": "https://basketball.on.ca", "sport": "Basketball", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    {"name": "HoopDome Toronto", "url": "https://hoopdome.com", "sport": "Basketball", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Soccer
    {"name": "Footy Sevens Toronto", "url": "https://www.footysevens.com", "sport": "Soccer", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    {"name": "Ontario Soccer", "url": "https://www.ontariosoccer.net", "sport": "Soccer", "role": "Sports Organization", "city": "Vaughan", "prov": "Ontario"},
    {"name": "North Toronto Soccer Club", "url": "https://ntsoccer.com", "sport": "Soccer", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    # Volleyball
    {"name": "Ontario Volleyball Association", "url": "https://www.ontariovolleyball.org", "sport": "Volleyball", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    {"name": "North Beach Volleyball", "url": "https://northbeachvolleyball.com", "sport": "Volleyball", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    {"name": "Beach Blast Toronto", "url": "https://www.beachblast.ca", "sport": "Volleyball", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Pickleball & Tennis
    {"name": "Fairgrounds Public Racket Club", "url": "https://visitfairgrounds.com", "sport": "Pickleball", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Ontario Tennis Association", "url": "https://www.tennisontario.com", "sport": "Tennis", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    {"name": "Pickleball Ontario", "url": "https://pickleballontario.org", "sport": "Pickleball", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    {"name": "Mayfair Clubs Toronto", "url": "https://www.mayfairclubs.com", "sport": "Tennis", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Badminton
    {"name": "Ontario Badminton Association", "url": "https://www.badmintonontario.ca", "sport": "Badminton", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    # Table Tennis/ Pingpong
    {"name": "My Table Tennis Club", "url": "https://www.mytabletennisclub.ca", "sport": "Table Tennis/ Pingpong", "role": "Sports Club / Run Club", "city": "Mississauga", "prov": "Ontario"},
    {"name": "Ontario Table Tennis Association", "url": "https://www.ontariotabletennis.com", "sport": "Table Tennis/ Pingpong", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    # American Football
    {"name": "Ontario Touch Football League", "url": "https://otfl.ca", "sport": "American Football", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    # Hockey/Field Hockey
    {"name": "True North Hockey Canada", "url": "https://www.truenorthhockey.com", "sport": "Hockey/Field Hockey", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    {"name": "Hockey Toronto", "url": "https://www.hockeytoronto.com", "sport": "Hockey/Field Hockey", "role": "Rec League", "city": "Toronto", "prov": "Ontario"},
    {"name": "Canlan Sports", "url": "https://www.canlansports.com", "sport": "Hockey/Field Hockey", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Running/ Track and Field
    {"name": "BlackToe Running Toronto", "url": "https://www.blacktoerunning.com", "sport": "Running/ Track and Field", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Culture Athletics", "url": "https://cultureathletics.com", "sport": "Running/ Track and Field", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Parkdale Roadrunners", "url": "https://www.parkdaleroadrunners.com", "sport": "Running/ Track and Field", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Canada Running Series", "url": "https://canadarunningseries.com", "sport": "Running/ Track and Field", "role": "Tournament Operator", "city": "Toronto", "prov": "Ontario"},
    {"name": "Toronto Marathon", "url": "https://www.torontomarathon.com", "sport": "Running/ Track and Field", "role": "Tournament Operator", "city": "Toronto", "prov": "Ontario"},
    # Cycling
    {"name": "Morning Glory Cycling Club", "url": "https://www.morningglorycyclingclub.com", "sport": "Cycling", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Dark Horse Flyers", "url": "https://www.darkhorseflyers.ca", "sport": "Cycling", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    # Swimming
    {"name": "Downtown Swim Club Toronto", "url": "https://www.downtownswimclub.com", "sport": "Swimming", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    {"name": "Swim Ontario", "url": "https://www.swimontario.com", "sport": "Swimming", "role": "Sports Organization", "city": "Toronto", "prov": "Ontario"},
    # Rock Climbing/ Bouldering
    {"name": "Basecamp Climbing Toronto", "url": "https://basecampclimbing.ca", "sport": "Rock Climbing/ Bouldering", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Boulderz Climbing Centre", "url": "https://www.boulderzclimbing.com", "sport": "Rock Climbing/ Bouldering", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "True North Climbing", "url": "https://www.truenorthclimbing.com", "sport": "Rock Climbing/ Bouldering", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Joe Rockhead's", "url": "https://www.joerockheads.com", "sport": "Rock Climbing/ Bouldering", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Dancing
    {"name": "Toronto Dance Salsa", "url": "https://www.torontodancesalsa.ca", "sport": "Dancing", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Underground Dance Centre", "url": "https://www.undergrounddance.com", "sport": "Dancing", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Baseball/Softball
    {"name": "Baseball Ontario", "url": "https://www.baseballontario.com", "sport": "Baseball/Softball", "role": "Sports Organization", "city": "Cambridge", "prov": "Ontario"},
    {"name": "Slo-Pitch National", "url": "https://www.slopitch.com", "sport": "Baseball/Softball", "role": "Tournament Operator", "city": "Toronto", "prov": "Ontario"},
    {"name": "Toronto Playgrounds Baseball", "url": "https://www.tpbaseball.ca", "sport": "Baseball/Softball", "role": "Sports Club / Run Club", "city": "Toronto", "prov": "Ontario"},
    # Golf
    {"name": "Golf Ontario", "url": "https://gao.ca", "sport": "Golf", "role": "Sports Organization", "city": "Uxbridge", "prov": "Ontario"},
    {"name": "Tracer Golf Toronto", "url": "https://tracergolf.ca", "sport": "Golf", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Hyrox/Crossfit, Weightlifting & Yoga/ Pilates
    {"name": "CrossFit Toronto", "url": "https://www.crossfittoronto.com", "sport": "Hyrox/Crossfit", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Academy of Lions", "url": "https://www.academyoflions.com", "sport": "Hyrox/Crossfit", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Sweat and Tonic Toronto", "url": "https://www.sweatandtonic.com", "sport": "Yoga/ Pilates", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Modo Yoga Toronto", "url": "https://modoyoga.com/toronto", "sport": "Yoga/ Pilates", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Altea Active Toronto", "url": "https://alteaactive.com", "sport": "Weightlifting", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    # Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)
    {"name": "Toronto BJJ", "url": "https://www.torontobjj.com", "sport": "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "OpenMat MMA Toronto", "url": "https://www.openmat.ca", "sport": "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Siam No. 1 Muay Thai Toronto", "url": "https://www.siamno1.com", "sport": "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
    {"name": "Cabbagetown Boxing Club", "url": "https://www.cabbagetownboxing.com", "sport": "Combat Sports (MMA, BJJ, Kickboxing/ Muay Thai)", "role": "Gym / Training Facility", "city": "Toronto", "prov": "Ontario"},
]

# ---------------------------------------------------------------------------
# Exclusions & Relevance Gates
# ---------------------------------------------------------------------------

_EXCLUDED_SLUGS = (
    "espn", "tsn", "sportsnet", "bleacherreport", "houseofhighlights", "barstool",
    "overtime", "nbcsports", "cbssports", "foxsports", "skysports", "dazn",
    "draftkings", "fanduel", "betmgm", "bet365", "caesars", "prizepicks", "underdogfantasy",
    "nike", "adidas", "puma", "underarmour", "lululemon", "gymshark", "sportchek",
    "footlocker", "dickssportinggoods", "decathlon", "gatorade", "redbull",
    "nba", "nfl", "nhl", "mlb", "mls", "ufc", "wwe", "fifa", "pgatour",
    "cbcnews", "ctvnews", "globalnews", "cp24", "bbcnews", "cnn", "abcnews",
    "cbsnews", "nbcnews", "foxnews", "6ixbuzz", "blogto", "narcity",
    "playyourcourt", "basketballreference", "sportsreference", "profootballreference",
    "hockeyreference", "baseballreference", "statmuse", "theringer", "billsimmons",
    "scoregolf", "golfdigest", "runnersworld", "theathletic",
    "ballislife", "yokkao", "fightcamp",
)

_ALLOWED_COUNTRIES = {
    "", "ca", "can", "canada", "us", "usa", "u.s.", "u.s.a.",
    "united states", "united states of america",
}

_FRANCHISE_OR_MEDIA_DOMAINS = (
    "playyourcourt.com", "playyourcourt", "superprof.ca", "superprof.com", "lessons.com",
    "thumbtack.com", "bark.com", "classpass.com", "groupon.com",
    "basketball-reference.com", "sports-reference.com", "pro-football-reference.com",
    "hockey-reference.com", "baseball-reference.com", "fbref.com", "statmuse.com",
    "transfermarkt.com", "theathletic.com", "theringer.com", "barstoolsports.com",
    "bleacherreport.com", "sbnation.com", "scoregolf.com", "golfdigest.com",
    "golf.com", "runnersworld.com", "espn.com", "tsn.ca", "sportsnet.ca",
    "si.com", "cbssports.com", "nbcsports.com", "foxsports.com",
    "nytimes.com", "npr.org", "marketplace.org",
)

_MEDIA_OR_STATS_RE = re.compile(
    r"(?:\bbasketball\s+stats\s+and\s+history\b|\bsports-reference\b|\bbasketball-reference\b|"
    r"\bthe\s+ringer\b|\bgrantland\b|\b30\s+for\s+30\b|\bhbo['’]?s\b|"
    r"\bhost\s+of\s+the\s+[\w\s]{2,35}\s+podcast\b|\bthe\s+[\w\s]{2,30}\s+podcast,\s+the\b|"
    r"\bthe\s+show\s+about\s+the\s+show\b|\bcanadian\s+golf\s+course\b|\bscoregolf\.com\b|"
    r"\bsports\s+media\s+network\b|\bnewsroom\b|\bsports\s+talk\s+radio\b|"
    r"\bi\s+talk\s+about\s+(?:basketball|football|soccer|hockey|baseball|sports)\s+and\s+movies\b)",
    re.IGNORECASE,
)

_ACTIVE_PARTNER_ROLE_RE = re.compile(
    r"\b(coach|coaching|trainer|training|instructor|lessons|clinics?|pickup|drop-?in|"
    r"open\s+gym|open\s+play|run\s+club|run\s+crew|running\s+club|rec\s+league|sports?\s+league|"
    r"social\s+club|sport\s*(?:&|and)\s*social|racket\s+club|pickleball\s+club|tennis\s+club|"
    r"badminton\s+club|table\s+tennis\s+club|cycling\s+club|bike\s+club|swim\s+club|masters\s+swim|"
    r"climbing\s+gym|bouldering|dance\s+studio|dance\s+crew|yoga\s+studio|pilates\s+studio|"
    r"volleyball\s+club|soccer\s+club|basketball\s+club|academy|dojo|gym|crossfit|hyrox|"
    r"bootcamp|bjj|jiu-?jitsu|muay\s+thai|boxing\s+club|organizer|intramurals?)\b",
    re.IGNORECASE,
)

_BSKY_HOBBYIST_DISQUALIFIER_RE = re.compile(
    r"(?:\bdad,\s*husband\b|\bhusband,\s*dad\b|\bipas?\b|\bmoves?\s+and\s+tv\b|"
    r"\bsoccer\s+referee,\s*trail\s+runner\b|\bsoftware\s+engineer\b|\bweb\s+developer\b|"
    r"\bphd\s+student\b|\blawyer\b|\battorney\b|\bjournalist\b|\bpodcaster\b)",
    re.IGNORECASE,
)

_GAMING_OR_BETTING_RE = re.compile(
    r"\b(nba\s*2k|2k\d{2}|ea\s*fc|fifa\s*\d{2}|madden\s*\d{2}|nhl\s*\d{2}|mlb\s*the\s*show|"
    r"esports|gaming\s*channel|gamer|mycareer|mypark|parlay|sports\s*betting|betting\s*picks|sportsbook|casino|odds)\b",
    re.IGNORECASE,
)

_OFF_TOPIC_CHANNEL_RE = re.compile(
    r"\b(true crime|homicide|suicide|police misconduct|guided meditation|meditations for|anxious mind|"
    r"astrology|tarot|crypto|forex|day trading|real estate investing|asmr|"
    r"former congresswoman|congresswoman|senator|marketplace host|npr|political analyst|u\.s\. representative)\b",
    re.IGNORECASE,
)

_ADULT_DOMAINS = (
    "onlyfans.com", "fansly.com", "justfor.fans", "loyalfans.com", "fanvue.com",
    "manyvids.com", "chaturbate.com", "pornhub.com", "xvideos.com", "xnxx.com",
    "cam4.com", "stripchat.com", "myfreecams.com", "camsoda.com", "brazzers.com",
    "fapello.com", "erome.com",
)

_ADULT_NSFW_RE = re.compile(
    r"(?:onlyfans|fansly|justfor\.?fans|loyalfans|fanvue|manyvids|chaturbate|pornhub|xvideos|xnxx|"
    r"\bporn\w*\b|\bnsfw\b|🔞|🍆|💦|cam\s*model|"
    r"adult\s*(?:actor|actress|performer|content|creator|entertainer|film|star)|"
    r"spicy\s*(?:link|page|content|site)|erotica|fetish|\bxxx\b|xxx(?=/|\s|$))",
    re.IGNORECASE,
)

_NON_SPORTS_IDENTITY_RE = re.compile(
    r"(?:\b(?:congressman|congresswoman|senator|member of parliament|u\.s\. representative|"
    r"representing\s+\w+(?:'s)?\s+\d+\w*\s+district|house\s+appropriations|"
    r"constitutional conservative|political junkie|politologist|far-right politics|people over politics|"
    r"editor-in-chief|columnist|reporter|journalist|(?:senior\s+)?(?:nba|nfl|nhl|mlb)\s+writer|"
    r"screenwriter|novelist|author\s*&|comic artist|storyboards?|illustration|"
    r"game design lecturer|improv coach|comedy doer|actress,|actor,|"
    r"professor of|associate prof|researcher of|write code for a living|"
    r"tech reviews?\s+for|pok[eé]mon|retro trophy hunter|consumer of basketball|"
    r"soccer mom|baseball mom|hockey mom|rodeo mom|basketball nerd|basketball enjoyer|"
    r"tennis fan|sports fan|cubs fan|premier league and tennis fan|fitness advocate|"
    r"speciality store|specialty store|curbside pickup only|accepted payment methods|"
    r"dating hub|speed dating|singles mixer|singles event|dating events?|theclicapp|meetinto|"
    r"transforming life centre|church\s+in|ministries|settlement services|culturelink|"
    r"girls out at events|weekend walks|weight loss challenge|lose pounds)\b|"
    r"\.house\.gov\b|\.senate\.gov\b)",
    re.IGNORECASE,
)

_CONCRETE_NON_FITNESS_SPORT_RE = re.compile(
    r"\b(basketball|hoops|streetball|soccer|futsal|footy|volleyball|beach volleyball|"
    r"tennis|table tennis|ping pong|pingpong|ping-pong|pickleball|padel|squash|badminton|"
    r"american football|flag football|touch football|ultimate frisbee|rugby|lacrosse|"
    r"hockey|field hockey|shinny|power skating|running|run club|run crew|marathon|5k|10k|trail running|"
    r"track and field|track & field|sprinting|cycling|cyclist|bike club|mountain biking|gravel|"
    r"swimming|swimmer|swim club|masters swim|triathlon|rock climbing|bouldering|climbing gym|"
    r"dancing|dance studio|dance crew|salsa|bachata|hip hop dance|hip-hop dance|choreography|"
    r"baseball|softball|slowpitch|slo-pitch|golf|boxing|kickboxing|muay thai|bjj|jiu-jitsu|jiu jitsu|"
    r"mma|wrestling|martial arts|weightlifting|powerlifting|bodybuilding|yoga|pilates|reformer|"
    r"dodgeball|kickball|rec league|intramural|pickup|drop-in)\b",
    re.IGNORECASE,
)

_FITNESS_CREDENTIAL_RE = re.compile(
    r"\b(personal trainer|fitness coach|strength coach|certified trainer|cscs|"
    r"hyrox|crossfit|calisthenics|hybrid athlete|functional fitness|group fitness|"
    r"bootcamp|boot camp|training tips|workouts?|conditioning|powerlifting|weightlifting|"
    r"olympic lifting|bodybuilding|fitness studio|fitness box|athletic club|fitness club|"
    r"longevity community|yoga|pilates|fitness creator|fitness influencer|fitness channel|fitness journey)\b",
    re.IGNORECASE,
)

_FITNESS_CASUAL_DISQUALIFIER_RE = re.compile(
    r"\b(gaming|cooking|baking|fashion|screenwriter|fairytales|actress|activist|congressman|whiskey|tech reviews)\b",
    re.IGNORECASE,
)


def _is_adult_or_nsfw_profile(*parts: Any) -> bool:
    """Return True if any profile text, handle, or extracted URL references OnlyFans/NSFW content."""
    chunks: List[str] = []
    for p in parts:
        if isinstance(p, (list, tuple, set)):
            chunks.extend(str(x or "") for x in p)
        elif isinstance(p, dict):
            chunks.extend(str(v or "") for v in p.values())
        elif p:
            chunks.append(str(p))
    blob = "\n".join(chunks)
    if not blob.strip():
        return False
    low = blob.lower()
    if any(dom in low for dom in _ADULT_DOMAINS):
        return True
    return bool(_ADULT_NSFW_RE.search(blob))


def _is_franchise_or_media_entity(*parts: Any) -> bool:
    """Return True if any URL, handle, or text belongs to a national booking aggregator, media outlet, or stats site."""
    chunks: List[str] = []
    for p in parts:
        if isinstance(p, (list, tuple, set)):
            chunks.extend(str(x or "") for x in p)
        elif isinstance(p, dict):
            chunks.extend(str(v or "") for v in p.values())
        elif p:
            chunks.append(str(p))
    low = "\n".join(chunks).lower()
    if not low.strip():
        return False
    return any(dom in low for dom in _FRANCHISE_OR_MEDIA_DOMAINS)


_LEGAL_OR_POLICY_URL_RE = re.compile(
    r"/(?:legal|privacy|privacy-policy|terms|terms-of-service|terms-of-use|cookie|cookies|disclaimer|gdpr|refund|shipping|unsubscribe)(?:/|$)",
    re.IGNORECASE,
)

# Intentionally excludes '.at' so US domain hacks like pureswe.at are not falsely rejected
_NON_NA_TLDS = (
    ".co.uk", ".org.uk", ".ac.uk", ".uk", ".com.au", ".org.au", ".au",
    ".co.nz", ".nz", ".ie", ".ru", ".su", ".de", ".fr", ".es", ".it",
    ".nl", ".be", ".ch", ".se", ".no", ".dk", ".fi", ".pl", ".pt", ".cz",
    ".in", ".co.in", ".jp", ".co.jp", ".kr", ".co.kr", ".cn", ".hk",
    ".sg", ".com.sg", ".my", ".ph", ".za", ".co.za", ".br", ".com.br",
    ".mx", ".ar", ".cl", ".ae", ".eu", ".tr", ".il", ".th",
)

_NON_NA_BIO_LOCATION_RE = re.compile(
    r"(?:\b(?:united kingdom|england|scotland|wales|london,?\s*uk|australia|australian|"
    r"melbourne|sydney|brisbane|bondi|new zealand|auckland|christchurch|wellington|"
    r"ireland|dublin|germany|berlin|singapore|hong kong|dubai|india|mumbai|delhi|bangalore|"
    r"south africa|cape town|johannesburg|events in asia|asia flag|mlp asia|"
    r"world dodgeball federation|gbp)\b|£\d|\+44\b|\+61\b|\+64\b)",
    re.IGNORECASE,
)

_NA_RESIDENCE_CUE_RE = re.compile(
    r"\b(canada|canadian|toronto|ontario|vancouver|montreal|calgary|ottawa|"
    r"united states|usa|nyc|los angeles|living in l\.?a\.?|chicago|austin|miami|"
    r"seattle|new jersey|california|texas|florida)\b",
    re.IGNORECASE,
)


def _has_non_na_tld(text_or_url: str) -> bool:
    """Return True if an email address, comma-separated email list, or URL uses a non-US/CA ccTLD."""
    s = (text_or_url or "").strip().lower()
    if not s:
        return False
    for part in s.split(","):
        tok = part.strip()
        if not tok:
            continue
        if "://" in tok:
            host = (urlparse(tok).netloc or "").split(":")[0].rstrip(".")
            if any(host.endswith(tld) for tld in _NON_NA_TLDS):
                return True
        elif "@" in tok:
            dom = tok.split("@", 1)[1].strip().rstrip(".")
            if any(dom.endswith(tld) for tld in _NON_NA_TLDS):
                return True
        else:
            host = tok.split("/")[0].split(":")[0].rstrip(".")
            if "." in host and any(host.endswith(tld) for tld in _NON_NA_TLDS):
                return True
    return False


def _is_allowed_north_american_country(country: str) -> bool:
    return (country or "").strip().lower() in _ALLOWED_COUNTRIES


def _is_authentic_sports_partner(
    name: str,
    handle: str,
    bio: str,
    primary_platform: str = "",
    video_title: str = "",
    raw_urls: Optional[List[str]] = None,
    country: str = "",
) -> bool:
    """
    Ensure discovered profiles are genuine North American sports/fitness creators, coaches,
    pickup hosts, or organizations — rejecting NSFW, franchises, media/stats outlets, politicians,
    gamers, non-NA accounts, and casual hobby bios.
    """
    if not _is_allowed_north_american_country(country):
        return False
    if _is_excluded_slug(name, handle):
        return False
    combined = f"{name} {handle} {bio}".strip()
    if re.search(r"[\u0900-\u097f\u0600-\u06ff\u0400-\u04ff\uac00-\ud7af\u3040-\u30ff\u4e00-\u9fff]", f"{name} {handle}"):
        return False
    if _is_adult_or_nsfw_profile(name, handle, bio, raw_urls or []):
        return False
    if _is_franchise_or_media_entity(name, handle, bio, raw_urls or []):
        return False
    if primary_platform not in ("meetup", "eventbrite", "website") and any(
        _has_non_na_tld(u) for u in (raw_urls or []) if u
    ):
        return False
    if not (country or "").strip() and _NON_NA_BIO_LOCATION_RE.search(combined) and not _NA_RESIDENCE_CUE_RE.search(combined):
        return False
    if _GAMING_OR_BETTING_RE.search(combined) or _OFF_TOPIC_CHANNEL_RE.search(combined):
        return False
    if _NON_SPORTS_IDENTITY_RE.search(combined):
        return False
    if _MEDIA_OR_STATS_RE.search(combined) and not re.search(
        r"\b(personal trainer|skills trainer|certified coach|run club|rec league|pickup|drop-in|bjj|crossfit)\b",
        combined,
        re.IGNORECASE,
    ):
        return False

    if primary_platform == "bluesky":
        if _BSKY_HOBBYIST_DISQUALIFIER_RE.search(combined):
            return False
        if not _ACTIVE_PARTNER_ROLE_RE.search(combined):
            return False

    if primary_platform == "youtube" and len((bio or "").strip()) < 10:
        if not (_CONCRETE_NON_FITNESS_SPORT_RE.search(name) or _FITNESS_CREDENTIAL_RE.search(name)):
            return False

    search_text = combined if (bio or "").strip() else f"{combined} {video_title}".strip()
    if not _SPORTS_RELEVANCE_RE.search(search_text):
        return False

    # Dedicated check when profile lacks a concrete sport and relies on fitness/gym/workout
    if not _CONCRETE_NON_FITNESS_SPORT_RE.search(search_text):
        if _FITNESS_CASUAL_DISQUALIFIER_RE.search(combined):
            return False
        has_cred = bool(_FITNESS_CREDENTIAL_RE.search(search_text))
        has_fit_brand = bool(
            re.search(
                r"(?:\b(?:fitness|fit|gym|crossfit|hyrox|lifting|calisthenics|bootcamp)\b|fitness|crossfit|hyrox)",
                f"{name} {handle}",
                re.IGNORECASE,
            )
        )
        if not (has_cred or has_fit_brand):
            return False

    return True


_SPORTS_RELEVANCE_RE = re.compile(
    r"\b(basketball|hoops|streetball|soccer|futsal|footy|volleyball|beach volleyball|"
    r"tennis|table tennis|ping pong|pingpong|ping-pong|pickleball|padel|squash|badminton|"
    r"american football|flag football|touch football|ultimate frisbee|rugby|lacrosse|"
    r"hockey|field hockey|shinny|skating|running|run club|run crew|marathon|5k|10k|trail|"
    r"track and field|track & field|sprinting|cycling|cyclist|bike club|mountain biking|gravel|"
    r"swimming|swimmer|swim club|masters swim|triathlon|rock climbing|bouldering|climbing gym|"
    r"dancing|dance studio|dance crew|salsa|bachata|hip hop dance|hip-hop dance|choreography|"
    r"baseball|softball|slowpitch|slo-pitch|golf|hyrox|crossfit|bootcamp|calisthenics|"
    r"weightlifting|powerlifting|bodybuilding|yoga|pilates|reformer|"
    r"boxing|kickboxing|muay thai|muay|bjj|jiu-jitsu|jiu jitsu|mma|wrestling|martial arts|"
    r"dodgeball|kickball|rec league|pickup|drop-in|intramural|athletics|strava|sport|fitness|trainer)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Strict Verified Email Extraction & Platform/SaaS/Sponsor Rejection
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,10})\b")
_BAD_EMAIL_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".css", ".js",
    ".woff", ".woff2", ".ttf", ".ico", ".mp4", ".mp3", ".pdf", ".json",
)
_BAD_EMAIL_DOMAINS = (
    # Social, community & link-in-bio platforms
    "youtube.com", "google.com", "gstatic.com", "linktr.ee", "beacons.ai",
    "stan.store", "hoo.be", "campsite.bio", "bio.site", "lnk.bio", "carrd.co",
    "komi.io", "solo.to", "taplink.cc", "instagram.com", "facebook.com",
    "tiktok.com", "twitter.com", "x.com", "twitch.tv", "bsky.app", "bsky.social",
    "pinterest.com", "pinterest.ca", "threads.net", "threads.com",
    "linkedin.com", "reddit.com", "strava.com", "meetup.com", "eventbrite.com",
    "eventbrite.ca",
    # Website builders, hosting, CMS, analytics, cookie/legal, music & SaaS platforms
    "wix.com", "wixpress.com", "squarespace.com", "shopify.com", "shopify.ca",
    "myshopify.com", "wordpress.org", "wordpress.com", "wpengine.com",
    "elementor.com", "godaddy.com", "bluehost.com", "cloudflare.com",
    "webflow.com", "weebly.com", "ghost.org", "ghost.io", "kajabi.com",
    "teachable.com", "gumroad.com", "skool.com", "patreon.com", "substack.com",
    "sentry.io", "mailchimp.com", "convertkit.com", "kit.com", "beehiiv.com",
    "hubspot.com", "calendly.com", "stripe.com", "paypal.com", "zendesk.com",
    "intercom.io", "termly.io", "iubenda.com", "cookiebot.com", "onetrust.com",
    "epidemicsound.com", "artlist.io", "musicbed.com", "soundstripe.com",
    "canva.com", "adobe.com", "gravatar.com", "schema.org", "w3.org",
    "amazonaws.com", "mutiny.app", "creator-spring.com", "teespring.com",
    "bonfire.com", "fourthwall.com", "redbubble.com", "etsy.com",
    # Sports league/gym SaaS & aggregator platforms (never partner personal/org outreach)
    "teamsnap.com", "leagueapps.com", "courtreserve.com", "mindbodyonline.com",
    "mindbody.io", "raceroster.com", "runsignup.com", "sportsengine.com",
    "amilia.com", "ezfacility.com", "active.com", "clubready.com",
    "glofox.com", "zenplanner.com", "pushpress.com", "wodify.com",
    "opensports.net", "playyon.com", "teamlinkt.com", "sportsillustrated.com",
    "playyourcourt.com", "superprof.ca", "superprof.com", "classpass.com", "bendingspoons.com",
    "brompton.com", "brompton.co.uk", "warrior.com", "ppatour-asia.com", "proswimwear.co.uk", "lava.top",
    *_FRANCHISE_OR_MEDIA_DOMAINS,
    # Adult / NSFW platforms
    *_ADULT_DOMAINS,
    # Major sports retail, gear, supplement & betting sponsor brands + affiliate trackers
    "nike.com", "adidas.com", "lululemon.com", "gymshark.com", "underarmour.com",
    "puma.com", "reebok.com", "newbalance.com", "asics.com", "hoka.com",
    "on-running.com", "runna.com", "gatorade.com", "lmnt.com", "drinklmnt.com", "whoop.com",
    "garmin.com", "fitbit.com", "oura.com", "peloton.com", "roguefitness.com",
    "wilson.com", "babolat.com", "selkirk.com", "joola.com", "taylormade.com",
    "callawaygolf.com", "titleist.com", "sportchek.ca", "runningroom.com",
    "decathlon.com", "draftkings.com", "fanduel.com", "betmgm.com", "bet365.com",
    "nordvpn.com", "betterhelp.com", "ag1.com", "drinkag1.com", "amazon.com",
    "amazon.ca", "walmart.com", "gopjn.com", "pjatr.com", "pjtra.com",
    "pntra.com", "pntrac.com", "avantlink.com", "shareasale.com", "awin1.com",
    "howl.me", "sjv.io", "pxf.io", "dpbolvw.net", "tkqlhce.com", "jdoqocy.com",
    "anrdoezrs.net",
    # Placeholders
    "example.com", "example.org", "domain.com", "email.com",
    "yourdomain.com", "yoursite.com", "company.com", "test.com", "localhost",
)

_BAD_EMAIL_LOCAL_PARTS = {
    "noreply", "no-reply", "donotreply", "do-not-reply", "mailer-daemon",
    "postmaster", "webmaster", "hostmaster", "abuse", "dmca", "privacy",
    "dataprotection", "gdpr", "security", "legal", "copyright",
    "accessibility", "unsubscribe", "notifications", "alerts", "billing",
    "accounts", "careers", "jobs", "hr", "spam", "root", "admin",
    "wordpress", "test", "user", "name", "yourname", "you", "email",
    "someone", "example", "sample", "filler", "placeholder", "sentry",
}

_PERSONAL_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "yahoo.ca", "outlook.com", "hotmail.com",
    "icloud.com", "me.com", "live.com", "aol.com", "proton.me",
    "protonmail.com", "msn.com", "rogers.com", "shaw.ca", "telus.net",
    "bell.net", "sympatico.ca",
}

_OUTREACH_CONTEXT_RE = re.compile(
    r"\b(business|inquir\w*|collab\w*|partner\w*|sponsor\w*|management|agency|talent|media|booking|press|contact|email|reach|work with|league|register|info|join)\b",
    re.IGNORECASE,
)
_FALSE_CONTEXT_RE = re.compile(
    r"\b(music by|music license|licensed by|theme by|powered by|built by|designed by|cookie policy|privacy policy|terms of service|terms of use|affiliate program terms|website by)\b",
    re.IGNORECASE,
)

_AFFILIATE_OR_RETAIL_HOSTS = (
    "amazon.", "amzn.", "amzlink.", "geni.us", "nike.", "adidas.", "lululemon.",
    "gymshark.", "underarmour.", "sportchek.", "runningroom.", "decathlon.",
    "kit.co", "rstyle.me", "liketk.it", "patreon.com", "buymeacoffee.com",
    "ko-fi.com", "paypal.", "venmo.com", "cash.app", "discord.gg", "discord.com",
    "youtube.com", "youtu.be", "bit.ly", "tinyurl.com", "goo.gl", "twitch.tv",
    "instagram.com", "tiktok.com", "facebook.com", "fb.com", "twitter.com",
    "x.com", "bsky.app", "pinterest.", "linkedin.com", "threads.net",
    "threads.com", "reddit.com", "strava.com", "meetup.com", "eventbrite.",
    "creator-spring.com", "teespring.com", "bonfire.com", "fourthwall.com",
    "spreadshop.com", "redbubble.com", "etsy.com", "shopltk.com", "shopmy.us",
    "ltk.app", "gopjn.com", "pjatr.com", "pjtra.com", "pntra.com",
    "pntrac.com", "avantlink.com", "shareasale.com", "awin1.com", "howl.me",
    "sjv.io", "pxf.io", "dpbolvw.net", "tkqlhce.com", "jdoqocy.com",
    "anrdoezrs.net", "draftkings.", "fanduel.", "betmgm.",
    "onlyfans.", "fansly.", "justfor.fans", "loyalfans.", "fanvue.", "manyvids.",
    "pornhub.", "xvideos.", "xnxx.", "chaturbate.",
    "jotform.com", "typeform.com", "docs.google.com", "forms.gle", "surveymonkey.com", "wufoo.com",
    "meetupstatic.com", "evbstatic.com", "evbuc.com", "googletagmanager.com",
    "googleapis.com", "gstatic.com", "cloudfront.net", "fastly.net", "akamaized.net",
    "playyourcourt.com", "spotify.com", "podcasts.apple.com", "soundcloud.com",
    "whatsapp.com", "t.me", "telegram.me", "strava.app.link",
    "brompton.com", "brompton.co.uk", "warrior.com", "ppatour-asia.com", "proswimwear.co.uk", "lava.top",
)

_BLOCKED_SOCIAL_HANDLES = {
    "onlyfans", "fansly", "justforfans", "loyalfans", "fanvue", "manyvids",
    "meetup", "meetuphq", "wix", "wixstudio", "squarespace", "shopify", "wordpress",
    "webflow", "godaddy", "canva", "linktr", "linktree", "beacons", "stanstore",
    "carrd", "eventbrite", "eventbritehelp", "strava", "youtube", "instagram", "tiktok", "facebook",
    "twitter", "x", "threads", "linkedin", "pinterest", "reddit", "bsky", "bluesky",
    "whatsapp", "telegram", "messenger", "signal",
    "bromptonbicycle", "brompton-bicycle", "proswimwear",
    "google", "apple", "meta", "amazon", "nike", "adidas", "spotify", "discord",
    "patreon", "substack", "mailchimp", "hubspot", "stripe", "cloudflare",
    "teamsnap", "leagueapps", "sportsengine", "mindbody", "raceroster", "active",
    "jotform", "jotform_official", "typeform", "mapbox", "mapbox-gl-js",
    "playyourcourt", "basketball-reference", "theringer", "espn", "tsn", "sportsnet",
    "home", "share", "sharer", "intent", "explore", "search", "login", "signup",
    "watch", "shorts", "privacy", "privacy-policy", "terms", "terms-of-service",
    "terms-of-use", "cookie-policy", "about", "help", "rsrc.php", "blog",
}

_LINK_HUB_HOSTS = (
    "linktr.ee", "beacons.ai", "stan.store", "bio.site", "linkin.bio",
    "solo.to", "taplink.cc", "campsite.bio", "hoo.be", "msha.ke",
    "carrd.co", "direct.me", "lnk.bio", "komi.io", "allmylinks.com",
)


def _root_domain(host_or_url: str) -> str:
    s = (host_or_url or "").strip().lower()
    if "://" in s:
        s = (urlparse(s).netloc or "").lower()
    s = s.split(":")[0].lstrip(".")
    if s.startswith("www."):
        s = s[4:]
    parts = [p for p in s.split(".") if p]
    if len(parts) >= 3 and parts[-2] in ("co", "com", "org", "net", "edu", "gov") and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return s


def _decode_cfemail(hex_str: str) -> str:
    """Decode Cloudflare [data-cfemail] obfuscated email addresses."""
    clean = (hex_str or "").strip()
    if len(clean) < 4 or len(clean) % 2 != 0:
        return ""
    try:
        key = int(clean[:2], 16)
        return "".join(chr(int(clean[i:i + 2], 16) ^ key) for i in range(2, len(clean), 2)).strip()
    except Exception:
        return ""


def _is_valid_outreach_email(email_addr: str) -> bool:
    el = (email_addr or "").lower().strip().strip(".,;:<>()[]\"'")
    if "@" not in el or any(el.endswith(ext) for ext in _BAD_EMAIL_EXTENSIONS):
        return False
    local, dom = el.split("@", 1)
    if not local or not dom or "." not in dom or len(local) > 64 or len(el) > 120:
        return False
    if local in _BAD_EMAIL_LOCAL_PARTS or local.startswith(("noreply", "no-reply", "donotreply")):
        return False
    if re.match(r"^\d+x$", local) or re.match(r"^[0-9a-f]{16,}$", local):
        return False
    if any(dom == bad or dom.endswith("." + bad) for bad in _BAD_EMAIL_DOMAINS):
        return False
    if any(dom.endswith(tld) for tld in _NON_NA_TLDS):
        return False
    return True


def _extract_clean_emails(
    text: str,
    allowed_site_domain: str = "",
    require_context_for_third_party: bool = False,
    explicit_mailto: bool = False,
) -> List[str]:
    """
    Extract verified business/outreach emails while rejecting platform, SaaS,
    league-software, sports-sponsor, hex-hash, placeholder, and asset filenames.
    """
    out: List[str] = []
    if not text:
        return out
    unescaped = urllib.parse.unquote(html_lib.unescape(text))
    cleaned_src = re.sub(r"(?:\\?u003[ce]|\\?u0026|\\?u002f|mailto:)", " ", unescaped, flags=re.IGNORECASE)
    cleaned_src = re.sub(r"\s*(?:\[\s*at\s*\]|\(\s*at\s*\))\s*", "@", cleaned_src, flags=re.IGNORECASE)
    cleaned_src = re.sub(r"\s*(?:\[\s*dot\s*\]|\(\s*dot\s*\))\s*", ".", cleaned_src, flags=re.IGNORECASE)
    allowed_root = _root_domain(allowed_site_domain) if allowed_site_domain else ""

    for m in _EMAIL_RE.finditer(cleaned_src):
        el = m.group(1).lower().strip()
        if not _is_valid_outreach_email(el):
            continue
        dom = el.split("@", 1)[1]
        dom_root = _root_domain(dom)
        if require_context_for_third_party and not explicit_mailto:
            is_own_or_personal = (
                dom in _PERSONAL_EMAIL_DOMAINS
                or dom_root in _PERSONAL_EMAIL_DOMAINS
                or (allowed_root and (dom_root == allowed_root or dom == allowed_root))
            )
            if not is_own_or_personal:
                win_start = max(0, m.start() - 140)
                win_end = min(len(cleaned_src), m.end() + 140)
                window = cleaned_src[win_start:win_end]
                if not _OUTREACH_CONTEXT_RE.search(window) or _FALSE_CONTEXT_RE.search(window):
                    continue
        if el not in out:
            out.append(el)
    return out


def _fetch_text(url: str, timeout: int = 7) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def _parse_audience_count(sub_text: str) -> int:
    if not sub_text:
        return 0
    m = re.search(r"([\d.,]+)\s*([KMB])?", sub_text.strip(), re.IGNORECASE)
    if not m:
        return 0
    try:
        num = float(m.group(1).replace(",", ""))
    except ValueError:
        return 0
    suffix = (m.group(2) or "").upper()
    if suffix == "K":
        num *= 1_000
    elif suffix == "M":
        num *= 1_000_000
    elif suffix == "B":
        num *= 1_000_000_000
    return int(round(num))


def _normalize_social_url(raw_url: str, keep_query: bool = False) -> str:
    u = (raw_url or "").strip().strip(".,;:<>()[]\"'")
    if not u:
        return ""
    if not u.lower().startswith(("http://", "https://")):
        u = "https://" + u.lstrip("/")
    try:
        p = urlparse(u)
        if not p.netloc or "." not in p.netloc:
            return ""
        host = p.netloc.lower()
        path = p.path.rstrip("/") or ""
        # Facebook numeric profiles require ?id=...; bare /profile.php is a broken dead link
        if ("facebook.com" in host or "fb.com" in host) and path.lower() == "/profile.php":
            qmap = parse_qs(p.query or "")
            fb_id = (qmap.get("id") or [""])[0].strip()
            if fb_id and fb_id.isdigit():
                return f"https://www.facebook.com/profile.php?id={fb_id}"
            return ""
        if not keep_query:
            return f"https://{host}{path}"
        return f"https://{host}{path}" + (f"?{p.query}" if p.query else "")
    except Exception:
        return ""


_ALL_SOCIAL_FIELDS = (
    "youtube_url", "instagram_url", "tiktok_url", "facebook_url", "x_url",
    "threads_url", "linkedin_url", "pinterest_url", "reddit_url",
    "strava_url", "bluesky_url", "meetup_url", "eventbrite_url",
)

_MEETUP_SKIP_PREFIXES = (
    "find", "topics", "cities", "about", "help", "login", "register",
    "lp", "blog", "pro", "apps", "privacy", "terms", "cookie",
)


def _classify_partner_links(raw_urls: List[str]) -> Dict[str, Any]:
    """Sort discovered external URLs into all 13 social/community profiles, link hubs, and website."""
    res: Dict[str, Any] = {k: "" for k in _ALL_SOCIAL_FIELDS}
    res["website"] = ""
    res["link_hubs"] = []

    for raw in raw_urls:
        norm = _normalize_social_url(raw)
        if not norm:
            continue
        try:
            host = (urlparse(norm).netloc or "").lower()
            path = (urlparse(norm).path or "").strip("/")
        except Exception:
            continue
        low_path = path.lower()
        if not path and any(
            s in host
            for s in (
                "youtube.", "instagram.", "tiktok.", "facebook.", "twitter.", "x.com",
                "threads.", "linkedin.", "pinterest.", "reddit.", "strava.", "meetup.", "bsky.",
            )
        ):
            continue

        first_seg = (low_path.split("/")[0] if low_path else "").lstrip("@")
        second_seg = (low_path.split("/")[1] if len(low_path.split("/")) > 1 else "").lstrip("@")
        if first_seg in _BLOCKED_SOCIAL_HANDLES:
            continue
        if first_seg in ("c", "user", "company", "school", "u") and second_seg in _BLOCKED_SOCIAL_HANDLES:
            continue

        if ("youtube.com" in host or host == "youtu.be") and not res["youtube_url"]:
            if low_path.startswith(("@", "channel/", "c/", "user/")):
                res["youtube_url"] = norm
        elif "instagram.com" in host and not res["instagram_url"]:
            if not any(low_path.startswith(skip) for skip in ("p/", "reel/", "explore/", "accounts/")):
                res["instagram_url"] = norm
        elif "tiktok.com" in host and not res["tiktok_url"]:
            if not low_path.startswith(("discover/", "tag/", "music/")):
                res["tiktok_url"] = norm
        elif ("facebook.com" in host or "fb.com" in host) and not res["facebook_url"]:
            if not any(low_path.startswith(skip) for skip in ("sharer", "share.php", "share/", "privacy", "policies", "tr")):
                res["facebook_url"] = norm
        elif ("twitter.com" in host or host == "x.com" or host == "www.x.com") and not res["x_url"]:
            if not any(low_path.startswith(skip) for skip in ("intent/", "share", "search")):
                res["x_url"] = norm
        elif ("threads.net" in host or "threads.com" in host) and not res["threads_url"]:
            if "/post/" not in low_path:
                res["threads_url"] = norm
        elif "linkedin.com" in host and not res["linkedin_url"]:
            if low_path.startswith(("in/", "company/", "school/")):
                res["linkedin_url"] = norm
        elif ("pinterest.com" in host or "pinterest.ca" in host) and not res["pinterest_url"]:
            if not any(low_path.startswith(skip) for skip in ("pin/", "search/", "_/", "ideas/")):
                res["pinterest_url"] = norm
        elif "reddit.com" in host and not res["reddit_url"]:
            if low_path.startswith(("u/", "user/", "r/")) and "/comments/" not in low_path:
                res["reddit_url"] = norm
        elif "strava.com" in host and not res["strava_url"]:
            if low_path.startswith(("clubs/", "athletes/")):
                res["strava_url"] = norm
        elif "bsky.app" in host and not res["bluesky_url"]:
            if low_path.startswith("profile/"):
                res["bluesky_url"] = norm
        elif "meetup.com" in host and not res["meetup_url"]:
            first_seg = low_path.split("/")[0] if low_path else ""
            if first_seg and first_seg not in _MEETUP_SKIP_PREFIXES:
                res["meetup_url"] = f"https://www.meetup.com/{path.split('/')[0]}"
        elif ("eventbrite.com" in host or "eventbrite.ca" in host) and not res["eventbrite_url"]:
            if low_path.startswith(("o/", "e/")) or (host not in ("www.eventbrite.com", "eventbrite.com", "www.eventbrite.ca", "eventbrite.ca")):
                res["eventbrite_url"] = norm
        elif any(hub in host for hub in _LINK_HUB_HOSTS):
            if norm not in res["link_hubs"]:
                res["link_hubs"].append(norm)
        elif not res["website"]:
            if (
                not any(skip in host for skip in _AFFILIATE_OR_RETAIL_HOSTS)
                and not _LEGAL_OR_POLICY_URL_RE.search(norm)
                and not _has_non_na_tld(norm)
            ):
                res["website"] = f"https://{host}" + (f"/{path}" if path and len(path) < 35 else "")

    return res


_MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)


def _parse_instagram_profile_html(raw_html: str) -> Dict[str, Any]:
    """Parse follower count, display name, and bio text from Instagram public meta tags."""
    out: Dict[str, Any] = {"followers": 0, "name": "", "bio": ""}
    if not raw_html:
        return out
    unesc = html_lib.unescape(raw_html)
    for pat in (
        r'([0-9][0-9.,]*\s*[KMB]?)\s+Followers',
        r'"edge_followed_by"\s*:\s*\{\s*"count"\s*:\s*(\d+)\s*\}',
    ):
        m = re.search(pat, unesc, re.IGNORECASE)
        if m:
            val = _parse_audience_count(m.group(1))
            if val > 0:
                out["followers"] = val
                break

    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(raw_html, "html.parser")
        for m_tag in soup.find_all("meta"):
            prop = (m_tag.get("property") or m_tag.get("name") or "").lower()
            cval = html_lib.unescape(m_tag.get("content") or "").strip()
            if not cval:
                continue
            if prop == "og:title" and not out["name"]:
                m_name = re.match(r"^(.+?)\s*\(@[A-Za-z0-9_.]+\)", cval)
                if m_name:
                    out["name"] = m_name.group(1).strip()
            if "on instagram:" in cval.lower() and not out["bio"]:
                m_bio = re.search(r'on Instagram:\s*["“]?(.*?)["”]?\s*$', cval, re.I | re.S)
                if m_bio:
                    out["bio"] = re.sub(r"\s+", " ", m_bio.group(1)).strip()[:550]
    except Exception:
        pass
    return out


def _parse_instagram_followers_html(raw_html: str) -> int:
    """Parse follower count from Instagram public og:description / meta HTML."""
    return int(_parse_instagram_profile_html(raw_html).get("followers") or 0)


def _fetch_instagram_profile_details(instagram_url_or_handle: str) -> Dict[str, Any]:
    raw = (instagram_url_or_handle or "").strip()
    if not raw:
        return {"followers": 0, "name": "", "bio": "", "slug": ""}
    if "instagram.com/" in raw.lower():
        path = (urlparse(raw).path or "").strip("/")
        slug = path.split("/")[0] if path else ""
    else:
        slug = raw.lstrip("@").split("/")[0]
    slug_low = slug.lower()
    if not slug or slug_low in ("p", "reel", "reels", "tv", "stories", "explore", "accounts", "about", "blog", "rsrc.php") or slug_low in _BLOCKED_SOCIAL_HANDLES:
        return {"followers": 0, "name": "", "bio": "", "slug": ""}
    try:
        url = f"https://www.instagram.com/{slug}/"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "curl/8.4.0", "Accept-Language": "en-US,en;q=0.9"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
        parsed = _parse_instagram_profile_html(body)
        parsed["slug"] = slug
        return parsed
    except Exception:
        return {"followers": 0, "name": "", "bio": "", "slug": slug}


def _fetch_instagram_followers(instagram_url: str) -> int:
    return int(_fetch_instagram_profile_details(instagram_url).get("followers") or 0)


def _parse_tiktok_profile_html(raw_html: str) -> Dict[str, Any]:
    """Parse primary profile userInfo (followers, nickname, bio, external bioLink) from TikTok HTML."""
    out: Dict[str, Any] = {"followers": 0, "name": "", "bio": "", "bio_link": ""}
    if not raw_html:
        return out
    mt = re.search(r'<script id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', raw_html, re.S)
    if mt:
        try:
            td = json.loads(mt.group(1))
            ui = ((td.get("__DEFAULT_SCOPE__") or {}).get("webapp.user-detail") or {}).get("userInfo") or {}
            user_obj = ui.get("user") or {}
            stats_obj = ui.get("stats") or {}
            out["followers"] = int(stats_obj.get("followerCount") or 0)
            out["name"] = (user_obj.get("nickname") or "").strip()
            sig = (user_obj.get("signature") or "").strip()
            if sig and sig.lower() != "no bio yet":
                out["bio"] = re.sub(r"\s+", " ", sig)[:550]
            blink = ((user_obj.get("bioLink") or {}).get("link") or "").strip()
            if blink:
                out["bio_link"] = blink
            if out["followers"] > 0 or out["name"]:
                return out
        except Exception:
            pass
    m = re.search(r'"followerCount"\s*:\s*(\d+)', raw_html)
    if m:
        try:
            out["followers"] = int(m.group(1))
        except ValueError:
            pass
    return out


def _parse_tiktok_followers_html(raw_html: str) -> int:
    """Parse followerCount from TikTok mobile profile HTML."""
    return int(_parse_tiktok_profile_html(raw_html).get("followers") or 0)


def _fetch_tiktok_profile_details(tiktok_url_or_handle: str) -> Dict[str, Any]:
    raw = (tiktok_url_or_handle or "").strip()
    if not raw:
        return {"followers": 0, "name": "", "bio": "", "bio_link": "", "handle": ""}
    if "tiktok.com/" in raw.lower():
        path = (urlparse(raw).path or "").strip("/")
        handle = path.split("/")[0] if path else ""
    else:
        handle = raw.split("/")[0]
    clean_h = handle.lstrip("@")
    if not clean_h or clean_h.lower() in ("discover", "tag", "music", "video", "live") or clean_h.lower() in _BLOCKED_SOCIAL_HANDLES:
        return {"followers": 0, "name": "", "bio": "", "bio_link": "", "handle": ""}
    at_handle = "@" + clean_h
    try:
        url = f"https://www.tiktok.com/{at_handle}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": _MOBILE_UA, "Accept-Language": "en-US,en;q=0.9"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
        parsed = _parse_tiktok_profile_html(body)
        parsed["handle"] = at_handle
        return parsed
    except Exception:
        return {"followers": 0, "name": "", "bio": "", "bio_link": "", "handle": at_handle}


def _fetch_tiktok_followers(tiktok_url: str) -> int:
    return int(_fetch_tiktok_profile_details(tiktok_url).get("followers") or 0)


def populate_partner_follower_counts(partner: Dict[str, Any]) -> Dict[str, Any]:
    """
    Populate per-platform follower counts (YouTube, Instagram, TikTok, Bluesky, Meetup)
    and recompute combined audience_count.
    """
    updated = dict(partner)
    prim = (updated.get("primary_platform") or "").lower()
    raw_aud = int(updated.get("audience_count") or 0)

    yt_f = int(updated.get("youtube_followers") or (raw_aud if prim == "youtube" else 0))
    ig_f = int(updated.get("instagram_followers") or (raw_aud if prim == "instagram" else 0))
    tt_f = int(updated.get("tiktok_followers") or (raw_aud if prim == "tiktok" else 0))
    bs_f = int(updated.get("bluesky_followers") or (raw_aud if prim == "bluesky" else 0))
    mu_m = int(updated.get("meetup_members") or (raw_aud if prim == "meetup" else 0))

    ig_url = (updated.get("instagram_url") or "").strip()
    tt_url = (updated.get("tiktok_url") or "").strip()
    if ig_url and ig_f <= 0:
        ig_f = _fetch_instagram_followers(ig_url)
    if tt_url and tt_f <= 0:
        tt_f = _fetch_tiktok_followers(tt_url)

    total = yt_f + ig_f + tt_f + bs_f + mu_m
    updated["youtube_followers"] = yt_f
    updated["instagram_followers"] = ig_f
    updated["tiktok_followers"] = tt_f
    updated["bluesky_followers"] = bs_f
    updated["meetup_members"] = mu_m
    updated["audience_count"] = max(total, raw_aud)
    return updated


def _is_excluded_slug(name: str, handle: str) -> bool:
    slug = re.sub(r"[^a-z0-9]", "", f"{name} {handle}".lower())
    return any(ex in slug for ex in _EXCLUDED_SLUGS)


def extract_visible_text_from_html(raw_html: str) -> str:
    """Strip scripts/styles/tags from HTML so geo & email extraction only scans visible page copy."""
    if not raw_html:
        return ""
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(raw_html, "html.parser")
        for tag in soup(["script", "style", "noscript", "svg", "head"]):
            tag.decompose()
        return " ".join(soup.get_text(" ", strip=True).split())[:9000]
    except Exception:
        cleaned = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", raw_html, flags=re.I | re.S)
        cleaned = re.sub(r"<[^>]+>", " ", cleaned)
        return " ".join(cleaned.split())[:9000]


def _extract_html_title_and_meta(raw_html: str) -> Tuple[str, str]:
    """Extract clean page <title> and meta description for curated organization pages."""
    if not raw_html:
        return "", ""
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(raw_html, "html.parser")
        title_txt = (soup.title.get_text(" ", strip=True) if soup.title else "").strip()
        meta_desc = ""
        for m in soup.find_all("meta"):
            if (m.get("name") or "").lower() in ("description", "og:description") or (m.get("property") or "").lower() == "og:description":
                val = (m.get("content") or "").strip()
                if val:
                    meta_desc = val
                    break
        return title_txt[:150], meta_desc[:450]
    except Exception:
        return "", ""


_SOCIAL_URL_SCAN_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:"
    r"linktr\.ee|beacons\.ai|stan\.store|bio\.site|linkin\.bio|solo\.to|taplink\.cc|"
    r"campsite\.bio|hoo\.be|msha\.ke|carrd\.co|direct\.me|lnk\.bio|komi\.io|allmylinks\.com|"
    r"youtube\.com/(?:@|channel/|c/|user/)|"
    r"facebook\.com/profile\.php\?id=\d+|"
    r"instagram\.com|tiktok\.com|facebook\.com|fb\.com|twitter\.com|x\.com|threads\.net|threads\.com|"
    r"linkedin\.com|pinterest\.com|pinterest\.ca|reddit\.com|"
    r"strava\.com/(?:clubs|athletes)|bsky\.app/profile|meetup\.com|eventbrite\.(?:com|ca)"
    r")/[A-Za-z0-9._/@%+-]+",
    re.IGNORECASE,
)

_CONTACT_NAV_WORDS = (
    "contact", "about", "work-with", "partner", "sponsor", "advertise",
    "media-kit", "mediakit", "collab", "press", "inquiry", "inquiries",
    "league", "club", "join", "team",
)


def _merge_socials_into(target: Dict[str, Any], raw_urls: List[str]) -> None:
    if not raw_urls:
        return
    extra = _classify_partner_links(raw_urls)
    for k in _ALL_SOCIAL_FIELDS:
        if not target.get(k) and extra.get(k):
            target[k] = extra[k]
    for hub in extra.get("link_hubs") or []:
        if hub not in target.setdefault("link_hubs", []):
            target["link_hubs"].append(hub)
    if not target.get("website") and extra.get("website"):
        target["website"] = extra["website"]


def _parse_html_page_signals(
    raw_html: str,
    page_url: str = "",
    allowed_site_domain: str = "",
    require_context_for_third_party: bool = False,
) -> Tuple[List[str], List[str], str, List[str]]:
    """Extract verified emails (mailto/cfemail/visible text), social/community URLs, visible text, and same-site contact links."""
    visible_text = extract_visible_text_from_html(raw_html)
    emails: List[str] = []
    social_urls: List[str] = []
    nav_candidates: List[str] = []

    base_root = _root_domain(page_url) if page_url else ""
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(raw_html, "html.parser")
        for a in soup.find_all("a", href=True):
            href = (a.get("href") or "").strip()
            low_href = href.lower()
            if low_href.startswith("mailto:"):
                for em in _extract_clean_emails(href, allowed_site_domain=allowed_site_domain, explicit_mailto=True):
                    if em not in emails:
                        emails.append(em)
                continue
            if _SOCIAL_URL_SCAN_RE.search(href) or any(dom in low_href for dom in _ADULT_DOMAINS):
                social_urls.append(href)
                continue
            if page_url and base_root:
                link_text = (a.get_text(" ", strip=True) or "").lower()
                if any(tok in low_href or tok in link_text for tok in _CONTACT_NAV_WORDS):
                    full_url = urljoin(page_url, href).split("#")[0].rstrip("/")
                    if full_url.startswith(("http://", "https://")) and _root_domain(full_url) == base_root:
                        if full_url not in nav_candidates:
                            nav_candidates.append(full_url)
        for el in soup.select("[data-cfemail]"):
            decoded = _decode_cfemail(el.get("data-cfemail", ""))
            if decoded and _is_valid_outreach_email(decoded) and decoded.lower() not in emails:
                emails.append(decoded.lower())
    except Exception:
        pass

    for em in _extract_clean_emails(
        visible_text,
        allowed_site_domain=allowed_site_domain,
        require_context_for_third_party=require_context_for_third_party,
    ):
        if em not in emails:
            emails.append(em)

    for m_href in re.findall(r'mailto:([^\s"\'<>?]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,10})', raw_html, re.IGNORECASE):
        decoded_href = urllib.parse.unquote(m_href).strip()
        if _is_valid_outreach_email(decoded_href) and decoded_href.lower() not in emails:
            emails.append(decoded_href.lower())

    for s_url in _SOCIAL_URL_SCAN_RE.findall(raw_html):
        if s_url not in social_urls:
            social_urls.append(s_url)

    return emails, social_urls, visible_text, nav_candidates


def _extract_page_signals(
    url: str,
    timeout: int = 5,
    allowed_site_domain: str = "",
    require_context_for_third_party: bool = False,
) -> Tuple[List[str], List[str], str]:
    try:
        raw_html = _fetch_text(url, timeout=timeout)
    except Exception:
        return [], [], ""
    emails, social_urls, visible_text, _ = _parse_html_page_signals(
        raw_html,
        page_url=url,
        allowed_site_domain=allowed_site_domain,
        require_context_for_third_party=require_context_for_third_party,
    )
    return emails, social_urls, visible_text


def _crawl_partner_website(
    website_url: str,
    need_email: bool = True,
    need_geo: bool = True,
) -> Tuple[List[str], List[str], str, str]:
    """
    Crawl partner homepage plus up to 4 verified contact/about/partnership subpages.
    Returns (emails, social_urls, geo_text, meta_description).
    """
    norm_home = _normalize_social_url(website_url)
    if not norm_home:
        return [], [], "", ""
    parsed_home = urlparse(norm_home)
    base_root = _root_domain(parsed_home.netloc)
    origin = f"{parsed_home.scheme}://{parsed_home.netloc}"

    emails: List[str] = []
    socials: List[str] = []
    geo_chunks: List[str] = []
    visited = set()
    meta_desc = ""

    def _absorb(page_url: str, raw_html: str) -> List[str]:
        pe, ps, pt, pnav = _parse_html_page_signals(
            raw_html,
            page_url=page_url,
            allowed_site_domain=base_root,
            require_context_for_third_party=True,
        )
        for em in pe:
            if em not in emails:
                emails.append(em)
        for su in ps:
            if su not in socials:
                socials.append(su)
        if pt:
            geo_chunks.append(pt)
        return pnav

    nav_links: List[str] = []
    home_key = norm_home.rstrip("/")
    visited.add(home_key)
    try:
        home_html = _fetch_text(norm_home, timeout=6)
        _, meta_desc = _extract_html_title_and_meta(home_html)
        nav_links = _absorb(norm_home, home_html)
    except Exception:
        pass

    if not need_email and geo_chunks and not need_geo:
        return emails, socials, "\n".join(geo_chunks)[:10000], meta_desc

    fallback_paths = (
        "/contact", "/contact-us", "/about", "/about-us",
        "/work-with-me", "/partnerships", "/sponsors", "/leagues", "/clubs",
    )
    candidates: List[str] = []
    for cand in list(nav_links) + [origin + p for p in fallback_paths]:
        ckey = cand.rstrip("/")
        if ckey not in visited and ckey not in candidates:
            candidates.append(ckey)

    subpages_checked = 0
    for sub_url in candidates:
        if subpages_checked >= 4 or (emails and not need_geo):
            break
        if emails and geo_chunks and len(socials) >= 2:
            break
        visited.add(sub_url)
        subpages_checked += 1
        try:
            sub_html = _fetch_text(sub_url, timeout=4)
            _absorb(sub_url, sub_html)
        except Exception:
            continue

    return emails, socials, "\n".join(geo_chunks)[:10000], meta_desc


def _fetch_youtube_recent_video_signals(nav_url: str, site_domain: str = "") -> Tuple[List[str], List[str], str]:
    """Check up to 2 recent video descriptions for business email, link hubs, Strava/Meetup/Eventbrite & geo."""
    if not nav_url:
        return [], [], ""
    emails: List[str] = []
    social_urls: List[str] = []
    desc_chunks: List[str] = []
    try:
        vhtml = _fetch_text(f"https://www.youtube.com{nav_url}/videos", timeout=6)
    except Exception:
        return [], [], ""

    vid_ids: List[str] = []
    for vid in re.findall(r'"videoId":"([A-Za-z0-9_-]{11})"', vhtml):
        if vid not in vid_ids:
            vid_ids.append(vid)
        if len(vid_ids) >= 2:
            break

    for vid in vid_ids:
        try:
            whtml = _fetch_text(f"https://www.youtube.com/watch?v={vid}", timeout=6)
        except Exception:
            continue
        m = re.search(r'"shortDescription":"((?:\\.|[^"\\])*)"', whtml)
        if not m:
            continue
        try:
            desc = json.loads('"' + m.group(1) + '"')
        except Exception:
            desc = ""
        if not desc:
            continue
        desc_chunks.append(desc[:2500])
        for em in _extract_clean_emails(desc, allowed_site_domain=site_domain, require_context_for_third_party=True):
            if em not in emails:
                emails.append(em)
        for su in _SOCIAL_URL_SCAN_RE.findall(desc):
            if su not in social_urls:
                social_urls.append(su)
        if emails and social_urls:
            break

    return emails, social_urls, "\n".join(desc_chunks)[:5000]


# ---------------------------------------------------------------------------
# Channel 1: YouTube Sports Creators, Pickup Hosts & Leagues
# ---------------------------------------------------------------------------

def _search_youtube_seed(
    query: str,
    default_sport: str,
    seed_partner_type: str,
    seed_partner_role: str,
) -> List[Dict[str, str]]:
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    try:
        html = _fetch_text(url, timeout=9)
    except Exception:
        return []

    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html)
    if not m:
        return []
    try:
        data = json.loads(m.group(1))
    except Exception:
        return []

    found: Dict[str, Dict[str, str]] = {}

    def _add_candidate(name: str, nav_url: str, title_hint: str = "") -> None:
        if not name or not nav_url:
            return
        if not (nav_url.startswith("/@") or nav_url.startswith("/channel/")):
            return
        if _is_excluded_slug(name, nav_url):
            return
        if _GAMING_OR_BETTING_RE.search(f"{name} {title_hint}") or _OFF_TOPIC_CHANNEL_RE.search(f"{name} {title_hint}"):
            return
        if nav_url not in found:
            found[nav_url] = {
                "nav_url": nav_url,
                "name": name,
                "default_sport": default_sport,
                "seed_topic": query,
                "video_title": title_hint,
                "seed_partner_type": seed_partner_type,
                "seed_partner_role": seed_partner_role,
            }

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            vr = obj.get("videoRenderer")
            if isinstance(vr, dict):
                vtitle = "".join(r.get("text", "") for r in ((vr.get("title") or {}).get("runs") or []))
                runs = (vr.get("ownerText") or {}).get("runs") or []
                if runs:
                    name = (runs[0].get("text") or "").strip()
                    nav_url = (
                        ((runs[0].get("navigationEndpoint") or {}).get("commandMetadata") or {})
                        .get("webCommandMetadata", {})
                        .get("url", "")
                    )
                    _add_candidate(name, nav_url, vtitle)
            cr = obj.get("channelRenderer")
            if isinstance(cr, dict):
                name = ((cr.get("title") or {}).get("simpleText") or "").strip()
                nav_url = (
                    ((cr.get("navigationEndpoint") or {}).get("commandMetadata") or {})
                    .get("webCommandMetadata", {})
                    .get("url", "")
                )
                _add_candidate(name, nav_url)
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for x in obj:
                walk(x)

    walk(data)
    return list(found.values())[:9]


def _fetch_youtube_partner_profile(seed: Dict[str, str]) -> Optional[Dict[str, Any]]:
    nav_url = seed["nav_url"]
    about_url = f"https://www.youtube.com{nav_url}/about"
    try:
        raw_about_html = _fetch_text(about_url, timeout=9)
    except Exception:
        return None

    m = re.search(r"var ytInitialData = (\{.*?\});</script>", raw_about_html)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
    except Exception:
        return None

    about: Dict[str, Any] = {}

    def find_about(obj: Any) -> None:
        if isinstance(obj, dict):
            if "aboutChannelViewModel" in obj:
                about.update(obj["aboutChannelViewModel"])
            for v in obj.values():
                find_about(v)
        elif isinstance(obj, list):
            for x in obj:
                find_about(x)

    find_about(data)
    if not about:
        return None

    country = (about.get("country") or "").strip()
    if not _is_allowed_north_american_country(country):
        return None

    desc = (about.get("description") or "").strip()
    if re.search(r"[\u0900-\u097f\u0600-\u06ff\u0400-\u04ff\uac00-\ud7af\u3040-\u30ff\u4e00-\u9fff]", f"{seed['name']} {desc}"):
        return None
    if not _is_authentic_sports_partner(
        seed["name"],
        nav_url,
        desc,
        primary_platform="youtube",
        video_title=seed.get("video_title", ""),
        country=country,
    ):
        return None

    sub_text = (about.get("subscriberCountText") or "").strip()
    sub_count = _parse_audience_count(sub_text)
    is_local_or_org = (
        country.lower() == "canada"
        or seed.get("seed_partner_type") == "sports_org"
        or bool(re.search(r"\b(toronto|gta|ontario|canada|vancouver|montreal|calgary|ottawa|league|club|pickup)\b", f"{seed['name']} {desc}", re.IGNORECASE))
    )
    min_subs = 50 if is_local_or_org else 500
    if 0 < sub_count < min_subs:
        return None

    _SPONSOR_LINK_TITLE_RE = re.compile(
        r"(%\s*off|use code|promo code|discount|coupon|sponsor|affiliate)",
        re.IGNORECASE,
    )
    raw_links: List[str] = []
    for l in (about.get("links") or []):
        vm = l.get("channelExternalLinkViewModel") or {}
        url_val = (vm.get("link") or {}).get("content", "")
        title_val = (vm.get("title") or {}).get("content", "")
        if not url_val:
            continue
        if _SPONSOR_LINK_TITLE_RE.search(title_val) and not _SOCIAL_URL_SCAN_RE.match(url_val):
            continue
        raw_links.append(url_val)
    raw_links.extend(_SOCIAL_URL_SCAN_RE.findall(desc))

    socials = _classify_partner_links([u for u in raw_links if u])
    site_domain = _root_domain(socials["website"]) if socials.get("website") else ""
    emails = _extract_clean_emails(desc, allowed_site_domain=site_domain, require_context_for_third_party=False)
    extra_geo_chunks: List[str] = []

    # 1. Linktree / Beacons / Stan.store / Hoo.be / Carrd
    for hub_url in socials["link_hubs"][:2]:
        hub_emails, hub_socials, hub_text = _extract_page_signals(
            hub_url, timeout=5, allowed_site_domain=site_domain, require_context_for_third_party=False
        )
        if hub_text:
            extra_geo_chunks.append(hub_text)
        raw_links.extend(hub_socials)
        for em in hub_emails:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hub_socials)
        if not site_domain and socials.get("website"):
            site_domain = _root_domain(socials["website"])

    # 2. Recent video descriptions when email or social coverage is still thin
    if not emails or not socials.get("website") or not socials.get("instagram_url"):
        vid_emails, vid_socials, vid_text = _fetch_youtube_recent_video_signals(nav_url, site_domain=site_domain)
        if vid_text:
            extra_geo_chunks.append(vid_text)
        for em in vid_emails:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, vid_socials)
        if not site_domain and socials.get("website"):
            site_domain = _root_domain(socials["website"])

    # 3. Deep crawl personal / org website (+ /contact, /about, /partnerships)
    if socials["website"] and (not emails or country in ("", "United States", "Canada")):
        site_emails, site_socials, site_text, _ = _crawl_partner_website(
            socials["website"],
            need_email=not bool(emails),
            need_geo=country in ("", "United States", "Canada"),
        )
        if site_text:
            extra_geo_chunks.append(site_text)
        for em in site_emails:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, site_socials)

    if _is_adult_or_nsfw_profile(seed["name"], nav_url, desc, raw_links, socials, extra_geo_chunks):
        return None
    if _is_franchise_or_media_entity(seed["name"], nav_url, desc, raw_links, socials):
        return None
    if _has_non_na_tld(socials.get("website") or "") or any(_has_non_na_tld(em) for em in emails):
        return None

    handle = nav_url.lstrip("/")
    slug_id = re.sub(r"[^A-Za-z0-9_-]", "_", handle)
    canonical_yt = f"https://www.youtube.com{nav_url}"

    return populate_partner_follower_counts({
        "partner_id": f"yt_{slug_id}",
        "name": seed["name"],
        "handle": handle if handle.startswith("@") else f"@{slug_id}",
        "primary_platform": "youtube",
        "profile_url": canonical_yt,
        "country": country,
        "_extra_geo_text": "\n".join(extra_geo_chunks)[:12000],
        "audience_count": sub_count,
        "youtube_followers": sub_count,
        "audience_text": sub_text or (f"{sub_count:,} subscribers" if sub_count else "YouTube Channel"),
        "default_sport": seed["default_sport"],
        "seed_topic": seed["seed_topic"],
        "seed_partner_type": seed.get("seed_partner_type", ""),
        "seed_partner_role": seed.get("seed_partner_role", ""),
        "bio": re.sub(r"\s+", " ", desc)[:600],
        "business_email": ", ".join(emails[:2]),
        "website": socials["website"] or (socials["link_hubs"][0] if socials["link_hubs"] else ""),
        "youtube_url": canonical_yt,
        "instagram_url": socials["instagram_url"],
        "tiktok_url": socials["tiktok_url"],
        "facebook_url": socials["facebook_url"],
        "x_url": socials["x_url"],
        "threads_url": socials["threads_url"],
        "linkedin_url": socials["linkedin_url"],
        "pinterest_url": socials["pinterest_url"],
        "reddit_url": socials["reddit_url"],
        "strava_url": socials["strava_url"],
        "bluesky_url": socials["bluesky_url"],
        "meetup_url": socials["meetup_url"],
        "eventbrite_url": socials["eventbrite_url"],
    })


# ---------------------------------------------------------------------------
# Channel 2: Live Meetup Sports Organizers, Pickup Hosts & Clubs
# ---------------------------------------------------------------------------

def _search_meetup_seed(keyword: str, location: str, default_sport: str) -> List[Dict[str, Any]]:
    url = (
        f"https://www.meetup.com/find/?keywords={urllib.parse.quote(keyword)}"
        f"&location={urllib.parse.quote(location)}&source=GROUPS"
    )
    try:
        raw_html = _fetch_text(url, timeout=9)
    except Exception:
        return []

    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', raw_html)
    if not m:
        return []
    try:
        next_data = json.loads(m.group(1))
    except Exception:
        return []

    apollo = next_data.get("props", {}).get("pageProps", {}).get("__APOLLO_STATE__", {})
    out: List[Dict[str, Any]] = []
    for k, grp in apollo.items():
        if not (k.startswith("Group:") and isinstance(grp, dict)):
            continue
        name = (grp.get("name") or "").strip()
        link = (grp.get("link") or "").strip()
        desc = (grp.get("description") or "").strip()
        if not name or not link or "meetup.com/" not in link:
            continue
        if not _is_authentic_sports_partner(name, link, desc, primary_platform="meetup"):
            continue

        members = int(((grp.get("stats") or {}).get("memberCounts") or {}).get("all") or 0)
        if 0 < members < 20:
            continue

        slug = urlparse(link).path.strip("/").split("/")[0]
        if not slug:
            continue
        ctry_code = (grp.get("country") or "").lower()
        if ctry_code not in ("ca", "us"):
            continue
        ctry = "Canada" if ctry_code == "ca" else "United States"
        clean_desc = extract_visible_text_from_html(desc)
        if not _is_authentic_sports_partner(name, link, clean_desc, primary_platform="meetup", country=ctry):
            continue
        out.append({
            "slug": slug,
            "name": name,
            "link": f"https://www.meetup.com/{slug}",
            "description": desc,
            "clean_description": clean_desc,
            "city": (grp.get("city") or "").strip(),
            "state": (grp.get("state") or "").strip(),
            "country": ctry,
            "members": members,
            "default_sport": default_sport,
            "seed_topic": keyword,
        })
    return out


def _enrich_meetup_group(grp: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    link = grp["link"]
    desc = grp.get("description") or ""
    clean_desc = grp.get("clean_description") or extract_visible_text_from_html(desc)
    emails = _extract_clean_emails(desc, require_context_for_third_party=False)
    raw_urls = list(_SOCIAL_URL_SCAN_RE.findall(desc)) + re.findall(r"https?://[^\s)<\]\"'>]+", desc, re.IGNORECASE)
    # Extract external URLs & emails strictly from the group's own description (not Meetup site chrome)
    extra_geo_chunks: List[str] = []
    socials = _classify_partner_links([u for u in raw_urls if u and "meetup.com" not in u.lower()])
    site_domain = _root_domain(socials["website"]) if socials.get("website") else ""

    for hub_url in socials["link_hubs"][:2]:
        he, hs, ht = _extract_page_signals(hub_url, timeout=5, allowed_site_domain=site_domain)
        if ht:
            extra_geo_chunks.append(ht)
        for em in he:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hs)
        if not site_domain and socials.get("website"):
            site_domain = _root_domain(socials["website"])

    if socials["website"] and not emails:
        se, ss, st, _ = _crawl_partner_website(socials["website"], need_email=True, need_geo=False)
        if st:
            extra_geo_chunks.append(st)
        for em in se:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, ss)

    if _is_adult_or_nsfw_profile(grp["name"], grp["slug"], clean_desc, raw_urls, socials, extra_geo_chunks):
        return None
    if _is_franchise_or_media_entity(grp["name"], grp["slug"], clean_desc, raw_urls, socials, emails):
        return None

    members = int(grp.get("members") or 0)
    slug = grp["slug"]
    return populate_partner_follower_counts({
        "partner_id": f"mu_{re.sub(r'[^A-Za-z0-9_-]', '_', slug)}",
        "name": grp["name"],
        "handle": f"meetup/{slug}",
        "primary_platform": "meetup",
        "profile_url": link,
        "country": grp.get("country") or "",
        "province_state": grp.get("state") or "",
        "city": grp.get("city") or "",
        "_extra_geo_text": "\n".join(extra_geo_chunks)[:8000],
        "audience_count": members,
        "meetup_members": members,
        "audience_text": f"{members:,} members" if members else "Meetup Group",
        "default_sport": grp["default_sport"],
        "seed_topic": grp["seed_topic"],
        "bio": re.sub(r"\s+", " ", clean_desc)[:600],
        "business_email": ", ".join(emails[:2]),
        "website": socials["website"] or (socials["link_hubs"][0] if socials["link_hubs"] else ""),
        "youtube_url": socials["youtube_url"],
        "instagram_url": socials["instagram_url"],
        "tiktok_url": socials["tiktok_url"],
        "facebook_url": socials["facebook_url"],
        "x_url": socials["x_url"],
        "threads_url": socials["threads_url"],
        "linkedin_url": socials["linkedin_url"],
        "pinterest_url": socials["pinterest_url"],
        "reddit_url": socials["reddit_url"],
        "strava_url": socials["strava_url"],
        "bluesky_url": socials["bluesky_url"],
        "meetup_url": link,
        "eventbrite_url": socials["eventbrite_url"],
    })


def _scrape_meetup_sports_groups(
    existing_ids: Optional[Set[str]] = None,
    max_new_meetup: int = 30,
) -> List[Dict[str, Any]]:
    discovered: Dict[str, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_search_meetup_seed, kw, loc, sp) for kw, loc, sp in MEETUP_SEARCH_SEEDS]
        for fut in as_completed(futs):
            try:
                for grp in fut.result():
                    pid = f"mu_{re.sub(r'[^A-Za-z0-9_-]', '_', grp['slug'])}"
                    if existing_ids and pid in existing_ids:
                        continue
                    discovered.setdefault(grp["slug"], grp)
            except Exception:
                pass

    targets = sorted(discovered.values(), key=lambda g: g.get("members", 0), reverse=True)[:max_new_meetup]
    results: List[Dict[str, Any]] = []
    if not targets:
        return results
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_enrich_meetup_group, g) for g in targets]
        for fut in as_completed(futs):
            try:
                item = fut.result()
                if item:
                    results.append(item)
            except Exception:
                pass
    return results


# ---------------------------------------------------------------------------
# Channel 3: Live Bluesky Sports Creators & Communities
# ---------------------------------------------------------------------------

def _fetch_bluesky_partner(
    actor: Dict[str, Any],
    default_sport: str,
    seed_topic: str,
    seed_partner_type: str,
) -> Optional[Dict[str, Any]]:
    handle = (actor.get("handle") or "").strip()
    name = (actor.get("displayName") or handle).strip()
    bio = (actor.get("description") or "").strip()
    raw_urls = re.findall(r"https?://[^\s)<\]\"']+", bio, re.IGNORECASE)
    if not handle or not _is_authentic_sports_partner(name, handle, bio, primary_platform="bluesky", raw_urls=raw_urls):
        return None

    followers = 0
    try:
        prof_raw = _fetch_text(
            f"https://public.api.bsky.app/xrpc/app.bsky.actor.getProfile?actor={urllib.parse.quote(handle)}",
            timeout=5,
        )
        prof = json.loads(prof_raw)
        followers = int(prof.get("followersCount") or 0)
    except Exception:
        pass
    is_local = bool(re.search(r"\b(toronto|gta|ontario|canada|vancouver|montreal|calgary)\b", f"{name} {bio}", re.IGNORECASE))
    if 0 < followers < (50 if is_local else 150):
        return None

    emails = _extract_clean_emails(bio)
    socials = _classify_partner_links(raw_urls)
    extra_geo_chunks: List[str] = []
    site_domain = _root_domain(socials["website"]) if socials.get("website") else ""

    for hub_url in socials["link_hubs"][:2]:
        he, hs, ht = _extract_page_signals(hub_url, timeout=4, allowed_site_domain=site_domain)
        if ht:
            extra_geo_chunks.append(ht)
        raw_urls.extend(hs)
        for em in he:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hs)
        if not site_domain and socials.get("website"):
            site_domain = _root_domain(socials["website"])

    if socials["website"] and not emails:
        se, ss, st, _ = _crawl_partner_website(socials["website"], need_email=True, need_geo=True)
        if st:
            extra_geo_chunks.append(st)
        for em in se:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, ss)

    if _is_adult_or_nsfw_profile(name, handle, bio, raw_urls, socials, extra_geo_chunks):
        return None
    if _is_franchise_or_media_entity(name, handle, bio, raw_urls, socials, emails):
        return None

    bsky_url = f"https://bsky.app/profile/{handle}"
    slug_id = re.sub(r"[^A-Za-z0-9_.-]", "_", handle)
    return populate_partner_follower_counts({
        "partner_id": f"bsky_{slug_id}",
        "name": name,
        "handle": f"@{handle}",
        "primary_platform": "bluesky",
        "profile_url": bsky_url,
        "country": "",
        "_extra_geo_text": "\n".join(extra_geo_chunks)[:8000],
        "audience_count": followers,
        "bluesky_followers": followers,
        "audience_text": f"{followers:,} followers" if followers else "Bluesky Profile",
        "default_sport": default_sport,
        "seed_topic": seed_topic,
        "seed_partner_type": seed_partner_type,
        "bio": re.sub(r"\s+", " ", bio)[:600],
        "business_email": ", ".join(emails[:2]),
        "website": socials["website"] or (socials["link_hubs"][0] if socials["link_hubs"] else ""),
        "youtube_url": socials["youtube_url"],
        "instagram_url": socials["instagram_url"],
        "tiktok_url": socials["tiktok_url"],
        "facebook_url": socials["facebook_url"],
        "x_url": socials["x_url"],
        "threads_url": socials["threads_url"],
        "linkedin_url": socials["linkedin_url"],
        "pinterest_url": socials["pinterest_url"],
        "reddit_url": socials["reddit_url"],
        "strava_url": socials["strava_url"],
        "bluesky_url": bsky_url,
        "meetup_url": socials["meetup_url"],
        "eventbrite_url": socials["eventbrite_url"],
    })


def _scrape_bluesky_sports_partners(
    existing_ids: Optional[Set[str]] = None,
    max_new_bsky: int = 25,
) -> List[Dict[str, Any]]:
    candidates: Dict[str, Tuple[Dict[str, Any], str, str, str]] = {}
    for query, default_sport, seed_ptype in BLUESKY_SEARCH_SEEDS:
        try:
            url = f"https://public.api.bsky.app/xrpc/app.bsky.actor.searchActors?q={urllib.parse.quote(query)}&limit=12"
            raw = _fetch_text(url, timeout=6)
            actors = json.loads(raw).get("actors") or []
            for a in actors:
                h = (a.get("handle") or "").strip()
                if not h:
                    continue
                pid = f"bsky_{re.sub(r'[^A-Za-z0-9_.-]', '_', h)}"
                if existing_ids and pid in existing_ids:
                    continue
                bname = (a.get("displayName") or h).strip()
                bbio = a.get("description", "")
                if h not in candidates and _is_authentic_sports_partner(bname, h, bbio, primary_platform="bluesky"):
                    candidates[h] = (a, default_sport, query, seed_ptype)
        except Exception:
            continue

    results: List[Dict[str, Any]] = []
    if not candidates:
        return results
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [
            ex.submit(_fetch_bluesky_partner, a, sp, q, pt)
            for a, sp, q, pt in list(candidates.values())[:max_new_bsky]
        ]
        for fut in as_completed(futs):
            try:
                item = fut.result()
                if item:
                    results.append(item)
            except Exception:
                pass
    return results


# ---------------------------------------------------------------------------
# Channel 4: Curated Live-Crawled Toronto/GTA & Canadian Sports Organizations
# ---------------------------------------------------------------------------

def _crawl_curated_org(seed: Dict[str, str]) -> Optional[Dict[str, Any]]:
    url = seed["url"]
    emails, social_urls, page_text, meta_desc = _crawl_partner_website(url, need_email=True, need_geo=True)
    if not page_text and not meta_desc and not emails and not social_urls:
        return None

    socials = _classify_partner_links(social_urls)
    for hub_url in socials["link_hubs"][:1]:
        he, hs, _ = _extract_page_signals(hub_url, timeout=4, allowed_site_domain=_root_domain(url))
        for em in he:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hs)

    host_slug = re.sub(r"[^A-Za-z0-9_-]", "_", _root_domain(url) or seed["name"].lower())
    bio_src = meta_desc or page_text[:450]
    return populate_partner_follower_counts({
        "partner_id": f"org_{host_slug}",
        "name": seed["name"],
        "handle": _root_domain(url),
        "primary_platform": "website",
        "profile_url": url,
        "country": "Canada",
        "province_state": seed.get("prov", "Ontario"),
        "city": seed.get("city", "Toronto"),
        "_extra_geo_text": page_text[:6000],
        "audience_count": 0,
        "audience_text": seed.get("role", "Sports Organization"),
        "default_sport": seed["sport"],
        "seed_topic": seed["sport"],
        "seed_partner_type": "sports_org",
        "seed_partner_role": seed.get("role", "Sports Organization"),
        "bio": re.sub(r"\s+", " ", bio_src)[:550],
        "business_email": ", ".join(emails[:2]),
        "website": url,
        "youtube_url": socials["youtube_url"],
        "instagram_url": socials["instagram_url"],
        "tiktok_url": socials["tiktok_url"],
        "facebook_url": socials["facebook_url"],
        "x_url": socials["x_url"],
        "threads_url": socials["threads_url"],
        "linkedin_url": socials["linkedin_url"],
        "pinterest_url": socials["pinterest_url"],
        "reddit_url": socials["reddit_url"],
        "strava_url": socials["strava_url"],
        "bluesky_url": socials["bluesky_url"],
        "meetup_url": socials["meetup_url"],
        "eventbrite_url": socials["eventbrite_url"],
    })


def _scrape_curated_canadian_orgs(existing_ids: Optional[Set[str]] = None) -> List[Dict[str, Any]]:
    targets = []
    for seed in CURATED_CANADIAN_ORG_SEEDS:
        host_slug = re.sub(r"[^A-Za-z0-9_-]", "_", _root_domain(seed["url"]) or seed["name"].lower())
        pid = f"org_{host_slug}"
        if existing_ids and pid in existing_ids:
            continue
        targets.append(seed)

    results: List[Dict[str, Any]] = []
    if not targets:
        return results
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(_crawl_curated_org, s) for s in targets]
        for fut in as_completed(futs):
            try:
                item = fut.result()
                if item:
                    results.append(item)
            except Exception:
                pass
    return results


# ---------------------------------------------------------------------------
# Channel 5: Eventbrite Toronto / GTA Sports & Pickup Organizers
# ---------------------------------------------------------------------------

def _search_eventbrite_toronto_seed(slug: str, default_sport: str) -> List[Dict[str, Any]]:
    url = f"https://www.eventbrite.ca/d/canada--toronto/{slug}/"
    try:
        raw_html = _fetch_text(url, timeout=9)
    except Exception:
        return []
    idx = raw_html.find("window.__SERVER_DATA__")
    brace = raw_html.find("{", idx) if idx != -1 else -1
    if brace == -1:
        return []
    try:
        sd, _ = json.JSONDecoder().raw_decode(raw_html[brace:])
    except Exception:
        return []

    events = ((sd.get("search_data") or {}).get("events") or {}).get("results") or []
    found: Dict[str, Dict[str, Any]] = {}
    for ev in events:
        if not isinstance(ev, dict):
            continue
        if ev.get("is_online_event") or ev.get("is_cancelled"):
            continue
        org_id = str(ev.get("primary_organizer_id") or "").strip()
        if not org_id or not org_id.isdigit():
            continue
        addr = ((ev.get("primary_venue") or {}).get("address") or {})
        ctry_code = str(addr.get("country") or "CA").upper()
        if ctry_code != "CA":
            continue
        ev_name = (ev.get("name") or "").strip()
        ev_sum = (ev.get("summary") or "").strip()
        city = (addr.get("city") or "Toronto").strip() or "Toronto"
        region = (addr.get("region") or "ON").strip() or "ON"
        if org_id not in found:
            found[org_id] = {
                "org_id": org_id,
                "event_title": ev_name,
                "event_summary": ev_sum,
                "city": city,
                "state": region,
                "default_sport": default_sport,
            }
    return list(found.values())


def _enrich_eventbrite_organizer(seed: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    org_id = seed["org_id"]
    org_url = f"https://www.eventbrite.ca/o/{org_id}"
    try:
        raw_html = _fetch_text(org_url, timeout=7)
    except Exception:
        return None
    org_name = ""
    org_bio = ""
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(raw_html, "html.parser")
        for m_tag in soup.find_all("meta"):
            prop = (m_tag.get("property") or m_tag.get("name") or "").lower()
            cval = html_lib.unescape(m_tag.get("content") or "").strip()
            if prop == "og:title" and cval and not org_name:
                org_name = cval
            elif prop == "og:description" and cval and not org_bio:
                org_bio = re.sub(r"\s+", " ", cval).strip()
    except Exception:
        pass
    if not org_name or org_name.lower() in ("eventbrite", "events", "organizer", "unnamed organizer", "unknown"):
        return None
    if "discover the best local events" in org_bio.lower():
        org_bio = ""
    combined_bio = f"{org_bio} | Hosting: {seed['event_title']} — {seed['event_summary']}".strip(" |")

    hrefs = [
        u for u in re.findall(r'href=["\'](https?://[^"\']+)["\']', raw_html, re.I)
        if not any(
            skip in u.lower()
            for skip in (
                "eventbrite.", "evbstatic.", "evbuc.", "googletagmanager.",
                "onetrust.", "cookielaw.", "googleapis.", "gstatic.", "facebook.com/tr",
            )
        )
    ]
    socials = _classify_partner_links(hrefs)
    emails = _extract_clean_emails(combined_bio)
    extra_geo_chunks: List[str] = []
    site_domain = _root_domain(socials["website"]) if socials.get("website") else ""

    for hub_url in socials["link_hubs"][:2]:
        he, hs, ht = _extract_page_signals(hub_url, timeout=5, allowed_site_domain=site_domain)
        if ht:
            extra_geo_chunks.append(ht)
        for em in he:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hs)
        if not site_domain and socials.get("website"):
            site_domain = _root_domain(socials["website"])

    if socials["website"] and not emails:
        se, ss, st, _ = _crawl_partner_website(socials["website"], need_email=True, need_geo=False)
        if st:
            extra_geo_chunks.append(st)
        for em in se:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, ss)

    if not _is_authentic_sports_partner(
        org_name,
        f"eventbrite/{org_id}",
        combined_bio,
        primary_platform="eventbrite",
        raw_urls=hrefs,
        country="Canada",
    ):
        return None
    if _is_adult_or_nsfw_profile(org_name, combined_bio, hrefs, socials, extra_geo_chunks):
        return None
    if _is_franchise_or_media_entity(org_name, combined_bio, hrefs, socials, emails):
        return None

    return populate_partner_follower_counts({
        "partner_id": f"eb_{org_id}",
        "name": org_name,
        "handle": f"eventbrite/{org_id}",
        "primary_platform": "eventbrite",
        "profile_url": org_url,
        "country": "Canada",
        "province_state": seed.get("state") or "Ontario",
        "city": seed.get("city") or "Toronto",
        "_extra_geo_text": "\n".join(extra_geo_chunks)[:6000],
        "audience_count": 0,
        "audience_text": "Eventbrite Organizer",
        "default_sport": seed["default_sport"],
        "seed_topic": seed["default_sport"],
        "bio": re.sub(r"\s+", " ", combined_bio)[:580],
        "business_email": ", ".join(emails[:2]),
        "website": socials["website"] or (socials["link_hubs"][0] if socials["link_hubs"] else ""),
        "youtube_url": socials["youtube_url"],
        "instagram_url": socials["instagram_url"],
        "tiktok_url": socials["tiktok_url"],
        "facebook_url": socials["facebook_url"],
        "x_url": socials["x_url"],
        "threads_url": socials["threads_url"],
        "linkedin_url": socials["linkedin_url"],
        "pinterest_url": socials["pinterest_url"],
        "reddit_url": socials["reddit_url"],
        "strava_url": socials["strava_url"],
        "bluesky_url": socials["bluesky_url"],
        "meetup_url": socials["meetup_url"],
        "eventbrite_url": org_url,
    })


def _scrape_eventbrite_toronto_organizers(
    existing_ids: Optional[Set[str]] = None,
    max_new_eb: int = 25,
) -> List[Dict[str, Any]]:
    by_org: Dict[str, Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(_search_eventbrite_toronto_seed, sl, sp) for sl, sp in EVENTBRITE_TORONTO_SEEDS]
        for fut in as_completed(futs):
            try:
                for item in fut.result():
                    pid = f"eb_{item['org_id']}"
                    if existing_ids and pid in existing_ids:
                        continue
                    by_org.setdefault(item["org_id"], item)
            except Exception:
                pass

    targets = list(by_org.values())[:max_new_eb]
    results: List[Dict[str, Any]] = []
    if not targets:
        return results
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_enrich_eventbrite_organizer, t) for t in targets]
        for fut in as_completed(futs):
            try:
                res = fut.result()
                if res:
                    results.append(res)
            except Exception:
                pass
    return results


# ---------------------------------------------------------------------------
# Channel 6: Web-Indexed Toronto / GTA Instagram & TikTok Sports Creators
# ---------------------------------------------------------------------------

_TORONTO_OR_CANADA_HINT_RE = re.compile(
    r"\b(toronto|gta|ontario|mississauga|brampton|markham|vaughan|richmond\s*hill|oakville|"
    r"burlington|pickering|ajax|whitby|oshawa|scarborough|north\s*york|etobicoke|east\s*york|"
    r"yorkville|parkdale|6ix|yyz|canada|canadian)\b",
    re.IGNORECASE,
)


def _search_ddg_lite_social_handles(query: str, platform: str) -> List[str]:
    time.sleep(0.35)
    try:
        data = urllib.parse.urlencode({"q": query}).encode("utf-8")
        req = urllib.request.Request(
            "https://lite.duckduckgo.com/lite/",
            data=data,
            headers={
                "User-Agent": USER_AGENT,
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return []

    unesc = urllib.parse.unquote(html_lib.unescape(raw))
    handles: List[str] = []
    if platform == "instagram":
        for m in re.finditer(r"instagram\.com/([A-Za-z0-9_.]{3,30})(?:[/?\"'\s<]|$)", unesc, re.I):
            slug = m.group(1).strip(".")
            low = slug.lower()
            if low in ("p", "reel", "reels", "tv", "stories", "explore", "accounts", "about", "blog", "rsrc.php", "legal", "developer"):
                continue
            if low in _BLOCKED_SOCIAL_HANDLES or _is_excluded_slug(slug, slug):
                continue
            if slug not in handles:
                handles.append(slug)
    elif platform == "tiktok":
        for m in re.finditer(r"tiktok\.com/@([A-Za-z0-9_.]{3,30})(?:[/?\"'\s<]|$)", unesc, re.I):
            slug = m.group(1).strip(".")
            low = slug.lower()
            if low in ("discover", "tag", "music", "video", "live") or low in _BLOCKED_SOCIAL_HANDLES or _is_excluded_slug(slug, slug):
                continue
            if slug not in handles:
                handles.append(slug)
    return handles[:10]


def _enrich_social_creator_seed(seed: Dict[str, str]) -> Optional[Dict[str, Any]]:
    plat = seed["platform"]
    slug = seed["handle"]
    default_sport = seed["default_sport"]
    seed_ptype = seed["seed_partner_type"]

    if plat == "instagram":
        prof = _fetch_instagram_profile_details(slug)
        followers = int(prof.get("followers") or 0)
        name = (prof.get("name") or slug).strip()
        bio = (prof.get("bio") or "").strip()
        profile_url = f"https://www.instagram.com/{slug}"
        raw_urls = re.findall(r"https?://[^\s)<\]\"']+", bio, re.I)
        pid = f"ig_{re.sub(r'[^A-Za-z0-9_.-]', '_', slug.lower())}"
        disp_handle = f"@{slug}"
    else:
        prof = _fetch_tiktok_profile_details(slug)
        followers = int(prof.get("followers") or 0)
        name = (prof.get("name") or slug).strip()
        bio = (prof.get("bio") or "").strip()
        profile_url = f"https://www.tiktok.com/@{slug.lstrip('@')}"
        raw_urls = re.findall(r"https?://[^\s)<\]\"']+", bio, re.I)
        if prof.get("bio_link"):
            raw_urls.append(prof["bio_link"])
        pid = f"tt_{re.sub(r'[^A-Za-z0-9_.-]', '_', slug.lstrip('@').lower())}"
        disp_handle = f"@{slug.lstrip('@')}"

    if followers < 120 or (not bio and followers < 500):
        return None
    if name.lower().startswith("user") and re.match(r"^user\d{6,}$", name.lower()):
        return None

    socials = _classify_partner_links(raw_urls)
    if plat == "instagram":
        socials["instagram_url"] = profile_url
    else:
        socials["tiktok_url"] = profile_url

    emails = _extract_clean_emails(bio)
    extra_geo_chunks: List[str] = []
    site_domain = _root_domain(socials["website"]) if socials.get("website") else ""

    for hub_url in socials["link_hubs"][:2]:
        he, hs, ht = _extract_page_signals(hub_url, timeout=5, allowed_site_domain=site_domain)
        if ht:
            extra_geo_chunks.append(ht)
        for em in he:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hs)
        if not site_domain and socials.get("website"):
            site_domain = _root_domain(socials["website"])

    if socials["website"] and not emails:
        se, ss, st, _ = _crawl_partner_website(socials["website"], need_email=True, need_geo=True)
        if st:
            extra_geo_chunks.append(st)
        for em in se:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, ss)

    if not _is_authentic_sports_partner(
        name,
        disp_handle,
        bio,
        primary_platform=plat,
        video_title=default_sport,
        raw_urls=raw_urls,
        country="Canada",
    ):
        return None
    if _is_adult_or_nsfw_profile(name, disp_handle, bio, raw_urls, socials, extra_geo_chunks):
        return None
    if _is_franchise_or_media_entity(name, disp_handle, bio, raw_urls, socials, emails):
        return None
    if _has_non_na_tld(socials.get("website") or "") or any(_has_non_na_tld(em) for em in emails):
        return None

    geo_blob = f"{name} {disp_handle} {bio} {socials.get('website', '')} {' '.join(emails)} {' '.join(extra_geo_chunks[:2])}"
    has_ca_or_gta = (
        bool(_TORONTO_OR_CANADA_HINT_RE.search(geo_blob))
        or site_domain.endswith(".ca")
        or any(em.endswith(".ca") for em in emails)
        or "toronto" in slug.lower()
        or "gta" in slug.lower()
        or "6ix" in slug.lower()
    )
    city_default = "Toronto" if has_ca_or_gta else ""
    prov_default = "Ontario" if has_ca_or_gta else ""
    ctry_default = "Canada" if has_ca_or_gta else ""

    row: Dict[str, Any] = {
        "partner_id": pid,
        "name": name,
        "handle": disp_handle,
        "primary_platform": plat,
        "profile_url": profile_url,
        "country": ctry_default,
        "province_state": prov_default,
        "city": city_default,
        "_extra_geo_text": "\n".join(extra_geo_chunks)[:8000],
        "audience_count": followers,
        "instagram_followers": followers if plat == "instagram" else 0,
        "tiktok_followers": followers if plat == "tiktok" else 0,
        "audience_text": f"{followers:,} followers",
        "default_sport": default_sport,
        "seed_topic": default_sport,
        "seed_partner_type": seed_ptype,
        "bio": bio[:580],
        "business_email": ", ".join(emails[:2]),
        "website": socials["website"] or (socials["link_hubs"][0] if socials["link_hubs"] else ""),
        "youtube_url": socials["youtube_url"],
        "instagram_url": socials["instagram_url"],
        "tiktok_url": socials["tiktok_url"],
        "facebook_url": socials["facebook_url"],
        "x_url": socials["x_url"],
        "threads_url": socials["threads_url"],
        "linkedin_url": socials["linkedin_url"],
        "pinterest_url": socials["pinterest_url"],
        "reddit_url": socials["reddit_url"],
        "strava_url": socials["strava_url"],
        "bluesky_url": socials["bluesky_url"],
        "meetup_url": socials["meetup_url"],
        "eventbrite_url": socials["eventbrite_url"],
    }
    return populate_partner_follower_counts(row)


def _scrape_toronto_social_creators(
    existing_ids: Optional[Set[str]] = None,
    max_new_social: int = 35,
) -> List[Dict[str, Any]]:
    discovered: Dict[str, Dict[str, str]] = {}
    with ThreadPoolExecutor(max_workers=2) as ex:
        futs = {
            ex.submit(_search_ddg_lite_social_handles, q, plat): (plat, sp, pt)
            for q, plat, sp, pt in TORONTO_SOCIAL_WEB_SEEDS
        }
        for fut in as_completed(futs):
            plat, sp, pt = futs[fut]
            try:
                for h in fut.result():
                    prefix = "ig" if plat == "instagram" else "tt"
                    pid = f"{prefix}_{re.sub(r'[^A-Za-z0-9_.-]', '_', h.lstrip('@').lower())}"
                    if existing_ids and pid in existing_ids:
                        continue
                    key = f"{plat}:{h.lower()}"
                    discovered.setdefault(
                        key,
                        {
                            "platform": plat,
                            "handle": h,
                            "default_sport": sp,
                            "seed_partner_type": pt,
                        },
                    )
            except Exception:
                pass

    targets = list(discovered.values())[:max_new_social]
    results: List[Dict[str, Any]] = []
    if not targets:
        return results
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs_enrich = [ex.submit(_enrich_social_creator_seed, s) for s in targets]
        for fut in as_completed(futs_enrich):
            try:
                item = fut.result()
                if item:
                    results.append(item)
            except Exception:
                pass
    return results


# ---------------------------------------------------------------------------
# Row Sanitization, Cross-Channel Deduplication & Deep Enrichment
# ---------------------------------------------------------------------------

_MULTI_TENANT_WEBSITE_ROOTS = {
    *_LINK_HUB_HOSTS,
    "skool.com", "thinkific.com", "kajabi.com", "teachable.com", "substack.com",
    "medium.com", "konnostore.ca", "shopify.com", "myshopify.com", "wixsite.com",
    "squarespace.com", "wordpress.com", "google.com", "meetup.com",
    "eventbrite.com", "eventbrite.ca", "rmr.training", "3hourbody.com",
}


def sanitize_stored_partner_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Re-validate and sanitize a stored partner row against current HTML, URL, email,
    NSFW, franchise/media, and North America rules. Returns None if row should be pruned.
    """
    prim_plat = (row.get("primary_platform") or "").lower()
    raw_pid = str(row.get("partner_id") or "")
    raw_site_before = (row.get("website") or "").strip()
    raw_email_before = (row.get("business_email") or "").strip()
    if prim_plat not in ("meetup", "eventbrite", "website") and not raw_pid.startswith("org_"):
        if _has_non_na_tld(raw_site_before) or _has_non_na_tld(raw_email_before):
            return None

    raw_urls_before = [raw_site_before] + [row.get(k) or "" for k in _ALL_SOCIAL_FIELDS]
    if _is_adult_or_nsfw_profile(row.get("name"), row.get("handle"), row.get("bio"), raw_urls_before):
        return None
    if _is_franchise_or_media_entity(row.get("name"), row.get("handle"), row.get("bio"), raw_urls_before, raw_email_before):
        return None

    cleaned = dict(row)
    bio = cleaned.get("bio") or ""
    if "<" in bio and ">" in bio:
        bio = extract_visible_text_from_html(bio)
    cleaned["bio"] = re.sub(r"\s+", " ", bio).strip()[:600]

    # Re-validate website and all 13 social links through current link sanitizer
    site = (cleaned.get("website") or "").strip()
    if site:
        if _LEGAL_OR_POLICY_URL_RE.search(site) or _has_non_na_tld(site):
            cleaned["website"] = ""
        elif any(h in site.lower() for h in _LINK_HUB_HOSTS):
            cleaned["website"] = _normalize_social_url(site)
        else:
            site_classified = _classify_partner_links([site])
            cleaned["website"] = site_classified.get("website") or ""

    for col in _ALL_SOCIAL_FIELDS:
        val = (cleaned.get(col) or "").strip()
        if not val:
            continue
        c_links = _classify_partner_links([val])
        cleaned[col] = c_links.get(col) or ""

    if not cleaned.get("instagram_url") and prim_plat != "instagram":
        cleaned["instagram_followers"] = 0
    if not cleaned.get("tiktok_url") and prim_plat != "tiktok":
        cleaned["tiktok_followers"] = 0
    if not cleaned.get("youtube_url") and prim_plat != "youtube":
        cleaned["youtube_followers"] = 0
    if not cleaned.get("bluesky_url") and prim_plat != "bluesky":
        cleaned["bluesky_followers"] = 0
    if not cleaned.get("meetup_url") and prim_plat != "meetup":
        cleaned["meetup_members"] = 0

    re_sum = sum(
        int(cleaned.get(fc) or 0)
        for fc in ("youtube_followers", "instagram_followers", "tiktok_followers", "bluesky_followers", "meetup_members")
    )
    cleaned["audience_count"] = re_sum
    if re_sum > 0:
        cleaned["audience_text"] = f"{re_sum:,} followers" if prim_plat != "meetup" else f"{re_sum:,} members"

    valid_emails = [
        em.strip().lower()
        for em in (cleaned.get("business_email") or "").split(",")
        if _is_valid_outreach_email(em)
    ]
    cleaned["business_email"] = ", ".join(dict.fromkeys(valid_emails))

    name = (cleaned.get("name") or "").strip()
    if name.lower() in ("organizer", "unnamed organizer", "eventbrite", "events", "unknown"):
        return None
    handle = (cleaned.get("handle") or "").strip()
    country = (cleaned.get("country") or "").strip()
    url_list = [cleaned.get("website") or ""] + [cleaned.get(k) or "" for k in _ALL_SOCIAL_FIELDS]

    if not _is_allowed_north_american_country(country):
        return None
    if not str(cleaned.get("partner_id") or "").startswith("org_"):
        if not _is_authentic_sports_partner(
            name,
            handle,
            cleaned["bio"],
            primary_platform=prim_plat,
            video_title=cleaned.get("primary_sport", ""),
            raw_urls=url_list,
            country=country,
        ):
            return None
    return cleaned


def _partner_identity_keys(row: Dict[str, Any]) -> List[str]:
    keys: List[str] = []
    site = (row.get("website") or "").strip()
    if site:
        dom = _root_domain(site)
        if dom and dom not in _MULTI_TENANT_WEBSITE_ROOTS and not any(dom.endswith("." + m) for m in _MULTI_TENANT_WEBSITE_ROOTS):
            keys.append(f"dom:{dom}")

    for field, prefix in (
        ("instagram_url", "ig"),
        ("youtube_url", "yt"),
        ("tiktok_url", "tt"),
        ("meetup_url", "mu"),
        ("eventbrite_url", "eb"),
    ):
        u = (row.get(field) or "").strip()
        if u:
            p = (urlparse(u).path or "").strip("/").lower()
            if p:
                keys.append(f"{prefix}:{p}")

    norm_name = re.sub(r"[^a-z0-9]", "", (row.get("name") or "").lower())
    if len(norm_name) >= 9:
        keys.append(f"name:{norm_name}")
    return keys


def _partner_priority_score(row: Dict[str, Any]) -> Tuple[int, int, int, int]:
    pid = str(row.get("partner_id") or "")
    has_outreach = 1 if (row.get("contacted") or (row.get("outreach_notes") or "").strip()) else 0
    is_curated = 1 if pid.startswith("org_") else 0
    has_email = 1 if (row.get("business_email") or "").strip() else 0
    aud = int(row.get("audience_count") or 0)
    return (has_outreach, is_curated, has_email, aud)


def _merge_two_partners(primary: Dict[str, Any], secondary: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(primary)
    for str_col in ("website", "bio", "city", "province_state", "country", *_ALL_SOCIAL_FIELDS):
        if not (merged.get(str_col) or "").strip() and (secondary.get(str_col) or "").strip():
            merged[str_col] = secondary[str_col]

    em_list: List[str] = []
    for src in (merged.get("business_email") or "", secondary.get("business_email") or ""):
        for em in src.split(","):
            e = em.strip().lower()
            if e and e not in em_list:
                em_list.append(e)
    merged["business_email"] = ", ".join(em_list[:2])

    for fcol in ("youtube_followers", "instagram_followers", "tiktok_followers", "bluesky_followers", "meetup_members"):
        merged[fcol] = max(int(merged.get(fcol) or 0), int(secondary.get(fcol) or 0))
    summed = sum(
        int(merged.get(c) or 0)
        for c in ("youtube_followers", "instagram_followers", "tiktok_followers", "bluesky_followers", "meetup_members")
    )
    merged["audience_count"] = max(summed, int(merged.get("audience_count") or 0), int(secondary.get("audience_count") or 0))

    if secondary.get("contacted") and not merged.get("contacted"):
        merged["contacted"] = 1
        merged["contacted_at"] = secondary.get("contacted_at") or merged.get("contacted_at") or ""
        merged["outreach_status"] = secondary.get("outreach_status") or "contacted"
    if not (merged.get("outreach_notes") or "").strip() and (secondary.get("outreach_notes") or "").strip():
        merged["outreach_notes"] = secondary["outreach_notes"]
    return merged


def deduplicate_and_merge_partners(rows: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Merge duplicate partner records sharing the same canonical domain, social profile, or exact org name.
    Returns (deduplicated_rows, dropped_partner_ids).
    """
    ordered = sorted(rows, key=_partner_priority_score, reverse=True)
    kept: List[Dict[str, Any]] = []
    key_to_idx: Dict[str, int] = {}
    dropped_ids: List[str] = []

    for r in ordered:
        keys = _partner_identity_keys(r)
        match_idx: Optional[int] = None
        for k in keys:
            if k in key_to_idx:
                match_idx = key_to_idx[k]
                break
        if match_idx is None:
            new_idx = len(kept)
            kept.append(dict(r))
            for k in keys:
                key_to_idx[k] = new_idx
        else:
            prev_pid = kept[match_idx].get("partner_id")
            dup_pid = r.get("partner_id")
            kept[match_idx] = _merge_two_partners(kept[match_idx], r)
            for k in _partner_identity_keys(kept[match_idx]):
                key_to_idx[k] = match_idx
            if dup_pid and dup_pid != prev_pid:
                dropped_ids.append(str(dup_pid))

    return kept, dropped_ids


def enrich_partner_profile_deep(partner: Dict[str, Any]) -> Dict[str, Any]:
    """Deep-crawl website contact/about/partnership subpages, link hubs, and recent YouTube videos."""
    updated = dict(partner)
    emails = [
        em.strip().lower()
        for em in (updated.get("business_email") or "").split(",")
        if _is_valid_outreach_email(em)
    ]
    site = (updated.get("website") or "").strip()
    site_domain = _root_domain(site) if site else ""
    socials: Dict[str, Any] = {k: updated.get(k, "") for k in _ALL_SOCIAL_FIELDS}
    socials["website"] = site
    socials["link_hubs"] = [site] if any(h in site.lower() for h in _LINK_HUB_HOSTS) else []
    extra_geo_chunks: List[str] = []

    country = (updated.get("country") or "").strip()
    need_geo = country in ("", "United States", "Canada") and not (updated.get("city") and updated.get("province_state"))

    for hub_url in list(socials["link_hubs"])[:2]:
        he, hs, ht = _extract_page_signals(hub_url, timeout=5, allowed_site_domain=site_domain)
        if ht:
            extra_geo_chunks.append(ht)
        for em in he:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, hs)
        if socials.get("website") and socials["website"] != hub_url:
            site = socials["website"]
            site_domain = _root_domain(site)

    if site and not any(h in site.lower() for h in _LINK_HUB_HOSTS):
        se, ss, st, _ = _crawl_partner_website(site, need_email=not bool(emails), need_geo=need_geo)
        if st:
            extra_geo_chunks.append(st)
        for em in se:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, ss)

    yt_url = (updated.get("youtube_url") or "").strip()
    if yt_url and (not emails or not updated.get("instagram_url") or need_geo):
        nav_url = urlparse(yt_url).path
        ve, vs, vt = _fetch_youtube_recent_video_signals(nav_url, site_domain=site_domain)
        if vt:
            extra_geo_chunks.append(vt)
        for em in ve:
            if em not in emails:
                emails.append(em)
        _merge_socials_into(socials, vs)

    updated["business_email"] = ", ".join(emails[:2])
    if socials.get("website"):
        updated["website"] = socials["website"]
    for k in _ALL_SOCIAL_FIELDS:
        if socials.get(k):
            updated[k] = socials[k]
    if extra_geo_chunks:
        updated["_extra_geo_text"] = "\n".join(extra_geo_chunks)[:12000]
    return updated


def scrape_sports_partners(
    existing_ids: Optional[Set[str]] = None,
    max_new_yt: int = 75,
    max_new_meetup: int = 30,
    max_new_bsky: int = 20,
    max_new_eb: int = 25,
    max_new_social: int = 35,
    include_curated_orgs: bool = True,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Discover Toronto/GTA, Canadian & North American sports creators, pickup organizers,
    and local sports organizations across YouTube, Meetup, Eventbrite Toronto, Web-Indexed IG/TikTok,
    Bluesky, and curated live org sites.
    """
    partners: List[Dict[str, Any]] = []
    logs: List[str] = []

    # 1. YouTube discovery across all 21 sports (round-robin across sports for even coverage)
    seed_by_nav: Dict[str, Dict[str, str]] = {}
    with ThreadPoolExecutor(max_workers=8) as search_exec:
        futs = [
            search_exec.submit(_search_youtube_seed, q, sp, pt, pr)
            for q, sp, pt, pr in YOUTUBE_SPORTS_SEEDS
        ]
        for fut in as_completed(futs):
            try:
                for item in fut.result():
                    nav = item["nav_url"]
                    slug_id = re.sub(r"[^A-Za-z0-9_-]", "_", nav.lstrip("/"))
                    pid = f"yt_{slug_id}"
                    if existing_ids and pid in existing_ids:
                        continue
                    seed_by_nav.setdefault(nav, item)
            except Exception:
                pass

    by_sport: Dict[str, List[Dict[str, str]]] = {}
    for item in seed_by_nav.values():
        by_sport.setdefault(item["default_sport"], []).append(item)

    new_yt_seeds: List[Dict[str, str]] = []
    idx = 0
    while len(new_yt_seeds) < max_new_yt:
        added = False
        for sp_items in by_sport.values():
            if idx < len(sp_items):
                new_yt_seeds.append(sp_items[idx])
                added = True
                if len(new_yt_seeds) >= max_new_yt:
                    break
        if not added:
            break
        idx += 1

    yt_results: List[Dict[str, Any]] = []
    if new_yt_seeds:
        with ThreadPoolExecutor(max_workers=8) as prof_exec:
            futs = [prof_exec.submit(_fetch_youtube_partner_profile, s) for s in new_yt_seeds]
            for fut in as_completed(futs):
                try:
                    p = fut.result()
                    if p:
                        yt_results.append(p)
                except Exception:
                    pass
    partners.extend(yt_results)
    logs.append(f"YouTube: {len(yt_results)} profiles")

    # 2. Meetup + Eventbrite Toronto + IG/TikTok Toronto + Bluesky + Curated Canadian Orgs concurrently
    with ThreadPoolExecutor(max_workers=5) as chan_exec:
        fut_mu = chan_exec.submit(_scrape_meetup_sports_groups, existing_ids, max_new_meetup)
        fut_eb = chan_exec.submit(_scrape_eventbrite_toronto_organizers, existing_ids, max_new_eb)
        fut_sc = chan_exec.submit(_scrape_toronto_social_creators, existing_ids, max_new_social)
        fut_bs = chan_exec.submit(_scrape_bluesky_sports_partners, existing_ids, max_new_bsky)
        fut_org = (
            chan_exec.submit(_scrape_curated_canadian_orgs, existing_ids)
            if include_curated_orgs
            else None
        )

        try:
            mu_res = fut_mu.result()
            partners.extend(mu_res)
            logs.append(f"Meetup: {len(mu_res)} sports groups")
        except Exception as exc:
            logs.append(f"Meetup error: {exc}")

        try:
            eb_res = fut_eb.result()
            partners.extend(eb_res)
            logs.append(f"Eventbrite Toronto: {len(eb_res)} organizers")
        except Exception as exc:
            logs.append(f"Eventbrite error: {exc}")

        try:
            sc_res = fut_sc.result()
            partners.extend(sc_res)
            logs.append(f"IG/TikTok Toronto: {len(sc_res)} creators")
        except Exception as exc:
            logs.append(f"IG/TikTok error: {exc}")

        try:
            bs_res = fut_bs.result()
            partners.extend(bs_res)
            logs.append(f"Bluesky: {len(bs_res)} profiles")
        except Exception as exc:
            logs.append(f"Bluesky error: {exc}")

        if fut_org is not None:
            try:
                org_res = fut_org.result()
                partners.extend(org_res)
                logs.append(f"Canadian Orgs: {len(org_res)} crawled")
            except Exception as exc:
                logs.append(f"Canadian Orgs error: {exc}")

    deduped, _ = deduplicate_and_merge_partners(partners)
    return deduped, logs
