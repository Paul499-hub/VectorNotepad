"""Messy personal records with one relevant note and one close alternative per query."""

# Each case gives the label, query, relevant note, and a competing note.
CASES = (
    (
        "exhibit_entry",
        "gallery sat, thread says come whenever?? the fabric one. actually need to book a slot or is the ticket enough",
        "gallery sat. main rooms whenever, yep. \"woven worlds\" is the fabric show + sep ticket. 14:40 on little pdf (14:20 in calendar was buffer). tea cup still in tote / tell E about stairs.",
        "fabric show sat / volunteer rota. arrive any time w staff lanyard. 14:40 = briefing in learning rm, no booking slot for us. send door list. screenshot has general ticket page open behind it.",
    ),
    (
        "ferry_bicycle",
        "island boat just me + normal bike. paid for foot already can i just wheel it on?? 513 i think",
        "513 ISLAND sat. one pax on foot. bike? left that box blank oops. need add a rack SPACE before fri. the person on phone said ticket gets me on, not the bike. don't take the good lock if rain.",
        "531 foot fare + bike, yes under bag size limit. mini folder counts as hand stuff if packed. marina shuttle ONLY, tab looked like island ferry cos same logo. full bike might be another rate.",
    ),
    (
        "archive_pencils",
        "town papers thurs - can i write in biro if it's on my own pad? bag rules screenshot cut off",
        "archive slot thur upstairs original papers. graphite + loose paper, biro goes in locker (even for own pad!! asked). bring proof of address ? that was library acct maybe. card on shelf.",
        "archive taking notes / own pad and pen fine for the open day family table downstairs; pens provided. upstairs rm shut that morning even tho invite said reading room. sat 10-12.",
    ),
    (
        "market_token",
        "cup depst, chucked receipt but got red disc somewhere. who gives the money back?",
        "coffee festival return: cup + red disc to any counter with green leaf. no receipt mentioned. had cash, ask if card different. main music tent didn't know. bring tote next time.",
        "red discs / stalls return desk by band = ride refunds before 6. blue counter next door takes empty food trays. i asked them abt cup deposit, they thought same system (wasn't on sign).",
    ),
    (
        "rehearsal_score",
        "river piece for actual gig, white pages or blue? ending was chopped i think",
        "actual concert / river glass: BLUE book. follow marks to jump last verse on p6 (fewer bars). white was read-through. no. 19 is choir seats not bar number. bring pegs.",
        "river glass white pages, ending stays intact for monday reading. mark breath using blue pencil. concert folders in same cupboard, don't nick the scores already laid out.",
    ),
    (
        "radio_battery",
        "tr9 radio while plugged into wall are the double-as being charged?? leaving it in van till spring",
        "TR-9 camper. socket runs it, no trickle charge into the AA tray. take loose disposables out for winter, even if adapter stays in bag. small crack near aerial ok. TR-6 pdf was first google result wrong one.",
        "TR-6 front desk set. shows battery icon when on wall, supplied pack stays clipped in to charge. looks like AA door but sealed pack. no camping trip, leave in office for next shift.",
    ),
    (
        "balcony_delivery",
        "long rail if wont go round stair bend who do i ring before marking it delivered",
        "balcony metal on fri. measured corner twice = long bit won't swing. lift via yard if crew able; if no, leave signature blank + ring Anya at installers. building guy just has gate key. call mom re dinner later.",
        "stairs day / handrail boxes. driver said use side entrance if truck can't turn. custodian has key, ring him before driver marks failed. these pieces short, 2 cartons not balcony length.",
    ),
    (
        "lantern_permit",
        "paper lights over the actual road? street dinner plans say yes i think but saw line thru something",
        "permit back (PDF FINAL). Lanterns YES within fenced square. row for overhead public roadway got crossed out by council. I put old mockup in same folder oops. need fewer strings / cable ties.",
        "Lantern layout mockup v3 shows line crossing lane. Public road arrow labels where it would hang, square plan underneath. This PDF got printed first and stuck in the permit folder before they answered.",
    ),
    (
        "hall_projection",
        "slides upstairs, little c slot only on this laptop. what's on their cable? grey bag?",
        "upstairs hall / dangling lead = big HDMI. little usb-c video dongle in grey bag with memory cards, pack. room sound lead is different. downstairs display easy but we're climbing stairs this time.",
        "grey bag plugged straight in downstairs last time. meeting display speaks USB C, video worked. bent full-size HDMI in cabinet there. upstairs booking moved from this room, same photo in group chat.",
    ),
    (
        "pool_wristband",
        "kid green braclet can go deep lane if i get in with her? local pool not slides place",
        "pool test wrist bands. green = teaching end only. 11yo needs lifeguard blue for deep even with me. wrist stamp from water park photo not this scheme. get goggles from R before wed.",
        "water park rules from birthday group: green clear to use deep slide once measured. Adults on spectator only stay outside water. Three green bands in kitchen from last time; local pool colours different.",
    ),
    (
        "darkroom_timer",
        "that 9 on sticky by stopwatch (roll17?) for the light or bath. getting them mixed up",
        "neg sleeve r17. f/8, test strip UNDER lamp 9 sec. tray first 30 sec move it gently. yellow sticky on timer says 9 with no unit, ugh. developer mix on back of other envelope.",
        "timer roll16: 9 min in developer, agitation after first half min. lamp times scribbled separately. red 9 on tape might be this one, check sleeve no. before doing anything.",
    ),
    (
        "clay_pickup",
        "studio bowl little split underneath. friday pickup or still going in oven again?",
        "shelf 3 / my crescent CRACK. they pulled it after bisque, won't glaze fire. sill by front window pick up before fri close. blue bowl still in bag at home. note 'crescent' shorthand is unhelpful.",
        "crescent STAMP bowl from shelf 2 ready to go back in oven for glaze. don't collect fri. Studio posted an updated Fri list for pieces put aside with cracks. photo crop cuts bottom off.",
    ),
    (
        "shed_hinge",
        "why is there light through top of tool cupboard door since we messed with it? timber gap",
        "plot tool cupboard: stuck after wet spell -> took a sliver off top to allow swollen timber some room. hinge fine on this one. same colour as shed door but it's the short one. still need brush.",
        "allotment big shed, top gap unchanged in photo. bottom corner drags; lower hinge screw is loose. look for spare before shaving wood. wet week again, wheelbarrow tyre flat.",
    ),
    (
        "photo_consent",
        "youth group faces ok on event website? have parental forms, don't remember what box ticked",
        "forms from group portrait zipped w event pics. signed yes to private print booklet, web blank across forms so don't post faces until separate opt-in. Jo said buildings pics are good. find pic of just chairs for header.",
        "website yes for youth hall OPEN DAY room pics, no people visible. Form in shared folder signed by organiser. Generic caption suggestions 'youth group portrait day' were pasted in with those files too.",
    ),
    (
        "plaque_spelling",
        "what did family finally say surname should look like on metal plaque? macauley / macauley w big a",
        "engraver proof reply: E. MacAuley. zoomed in email, A capital even in middle. table plan says Macauley because imported off RSVP. replace in proof only for now. finish should be brushed not shiny.",
        "guest list for plaque reception: E. Macauley exactly as booking. Keep for seating until family's correction gets back. First proof included the guest list as second attachment by accident.",
    ),
    (
        "apron_laundry",
        "red volunteer things wash with white towels y/n? the new ones not old cloth",
        "new red bibs: bled into sink just rinsing. cold load on their own initially, not kitchen towels. put note on lid of washer; blue bag is for clean aprons. dryer had coins in filter.",
        "hot kitchen load = white towels + red old wiping cloths ok, tested last season. Separate orange bag near it marked first wash has volunteer bibs. red labels on both bags, brilliant.",
    ),
    (
        "stamp_album",
        "ungummed ones without glue ever. black book or blue? different to soaked ones",
        "on stamp desk 'proofs' aka trial prints never gummed, black binder by sample pages. post ones that i soaked flat after taking off letters are in blue book. don't mix based on backs alone. order more hinges.",
        "blue album p7 'no gum' in catalogue because washed off envelope. postmarks visible on some. proof pages say printer sample elsewhere. The two sticky labels both just read ungummed.",
    ),
    (
        "scarf_gauge",
        "swatch too narrow scarf. did i go down a needle or up? rib different",
        "scarf sample 24/10cm, pattern wanted fewer. got wider going 3.5 to 4 mm. keep skinny needle at rib end or it flares. measure NOT stretched. note on 4 mm packet says hat also.",
        "hat sample too wide, put 4 mm down to 3.5 and stitch tightened. rib in scarf still 3.5 too. needles have same blue tips check number. last size check was pre-wash.",
    ),
    (
        "mosaic_grout",
        "when take masking off little tile tray rim. after dry dry?",
        "tray done, wipe at damp firm stage + lift tape round rim NOW-ish before grout hardens against it. don't polish till tomorrow. smudge on tile 4 can wait. Old strip has timing for wall thing.",
        "wall tile sample tape shows cuts. strip it before adhesive, not when wet with grout. floor tray was off to side. leave labels on loose pieces till sorted.",
    ),
    (
        "violin_case",
        "who's got broken clasp box, mine. not the strings order. violin actually home?",
        "case latch only ticket with Sora Bell workshop. empty hard box there. violin in borrowed soft bag under bed (check cat hasn't sat on it). clasp part maybe in next delivery. ticket with pen-circle.",
        "Sora Bell job on viola restrung. instrument AND hard case at shop. clasp ok on theirs although box scuffed. collect after invoice. We both got intake email same morning.",
    ),
    (
        "spare_badge",
        "guest at like 18.15 - can spare card from recep drawer open it after doors shut?",
        "after 18 office: guest passes from recep no longer work. host meets lobby to escort upstairs. staff badge in locked drawer is separate. print visitor name before leaving; calendar says 18:15.",
        "evening duty sheet: spare staff pass opens doors after half six fine, only employees signed by duty mgr. request came in for late visitor too but don't give them this pass.",
    ),
    (
        "warehouse_pallet",
        "batch label wont beep. not address part. put where while they look at it?",
        "dispatch scribble BATCH scan fail -> bay C orange hold, note pallet ref. get inventory to look. yellow stickers for delivery address faults go elsewhere. Terry moved scanner charger by kettle.",
        "dispatch bay D / barcode scans but destination sticker mangled. print address at left desk and relabel. one orange hold card on printer was left from inventory shift not needed here.",
    ),
    (
        "cash_drawer",
        "end of booth, how much change stays for first thing tomorrow? one bag also says 45",
        "close counter. leave 45 euro coin/smalls in actual till for tomorrow float. bag takings over this, sign number. count left after grabbing snacks from bag? no that's mine, not stall money.",
        "45 euro pouch for yesterday's booked tickets -> treasurer, keep sealed. booth float job on next line of rota. receipt note \"leave till\" meant leave cash sheet by it, not pouch.",
    ),
    (
        "guest_invoice",
        "V kell travel claim done? which pdf send her to avoid second expense in finance",
        "V. Kell reimbursed batch 709. send paid copy ONLY to her, signature and rail receipts already finance. J Kell in another tab needs blank form. both asked about hotel but train was only claimed.",
        "J. Kell waiting on travel reimbursement, send form for receipts. batch 709 search result is V not J. Sandra imported both into same sheet without initials, messy.",
    ),
    (
        "stock_sample",
        "front bottles count as stock? they look sealed from where im standing",
        "stall count exclude fake bottles in front acrylic display, all empty dot on cap. Sale stock is sealed stuff in cardboard trays behind drape. one tray missing price labels doesn't mean demo.",
        "real stock on SIDE rack bottles sealed, count once priced. display refill due thurs. Acrylic stand on front edge filled w empties, don't move to shelf if same labels as new ones.",
    ),
    (
        "garden_waitlist",
        "allotmnt moved other side town are we put at bottom now?? same council",
        "allotment email. address update by day30. stays same town -> old waiting date stays, no rejoin. outside boundary loses eligibility. moved from east to west not neighboring town. payment instructions in attachment are for assigned plots.",
        "workshop branch switch re-registers w new date on waiting list. Both branches same town. Allotment list not run by us; group chat mixed these replies together.",
    ),
    (
        "studio_noise",
        "can i use the big saw after 7.30 if we booked bench till nine? wed",
        "weekday panel saw + extractor need off by 19:30. bench hand jobs ok until 21 door shuts. Jo printed booking end time not tool cutoff. sandpaper in kitchen drawer for some reason.",
        "wed late bench booking to 21, says 'assembly'. log lists panel saw from earlier session too (copied template). Quiet hours notice by machine has separate time, don't go by booking duration.",
    ),
    (
        "canal_lock",
        "kayak wait while lock lowering boat, yellow or ramp? dont wanna get in their way",
        "hold UPSTREAM at yellow marker while gates operating. don't hang off ramp near launch where people unload gear. red marker = road turn, unrelated. scrap of map has arrow drawn backwards next to pub, ignore.",
        "park at red marker road side, carry to launch ramp. use ramp to prepare kayak when locks closed for maintenance. brochure marks yellow area upstream but doesn't show road there.",
    ),
    (
        "floor_finish",
        "rug back on dining floor? socks were ok already but oil coat saturday",
        "dining room oil sat midday. socks next day yes. RUG wait full wk (7 days) so it cures and doesn't print weave. note “2 days” is landing furniture one, i mixed up pages. save leftover oil for edge.",
        "landing lacquer tues. furniture after two days, walk next day. Rug rolled up on landing too, but it's dining room's. That floor was the oil kit not this lacquer quote.",
    ),
    (
        "window_order",
        "kitchen pane measuring quote. send exact glass size or number between wood lips?",
        "kitchen east broken sash: measure gap from rebate to rebate w/h, glazier deducts what they need. don't use smaller size from old bits. photo side on too dark retake. call before noon.",
        "frame shop wants old glass outer size to cut same again, keep mat. Opening in wood is wider under rebate. Window photo got sent along because filenames both IMG_004, ignore that one.",
    ),
    (
        "freezer_batch",
        "sauce minus fish. which tub? dates same. green one from shelf by frozen peas maybe",
        "shelf 2 green lid sauce scooped BEFORE anchovies. pink lid fish/extra olives, both 6/5. Peas stuffed behind them. green on shelf 1 is SALAD not same tub. need sticky labels that stick.",
        "olive salad 6/5 shelf ONE green lid, anchovies in it. no-fish guest sauce isn't this, even if note says “green in freezer”. spilled brine under veg drawer wipe.",
    ),
    (
        "coffee_grind",
        "drip gone thro too fast / watery. dial up or down last time?",
        "pour-over 2 min thin so dial 19 → 16, finer on our grinder. temp still 93. result decent. someone wrote coarse on slip for french press same day, other method. buy filters #2.",
        "press was gritty. 16 -> 19 coarser dial, less fines in cup. no drawdown on this one. Used old pour-over card to write it so heading says drip. water 93 too.",
    ),
    (
        "cider_crate",
        "empty cider deposit stuff, clean plastic carrier all inside or just glass?",
        "cider club empties rinse bottles please. plastic carrier just dry + nothing left in it per distributor. don't re-wash plastic carrier. cooler from caterer other agreement. check if 2 empties at back door.",
        "catering crate return deposit requires the inside cleaned (juice pooled under insert). lid fits other soda crates too. Cider distributor carrier not on equipment hire sheet.",
    ),
    (
        "recipe_for_tray",
        "what pan for oatbar fail, burnt round rim still goo middle",
        "trial3 dry edges / rawish ctr in DARK metal pan. Next day glass on lower rack better, same mix. shopping list under baking times. brownie test wanted metal but that's other thing.",
        "dark pan brownie, parchment made lifting easier and middle set. glass spare went to oatbar demo. I don't think this is the pan photo from the burnt oats, desk copies got mixed.",
    ),
    (
        "tea_tin",
        "rob no caffeine, what tin was the tea? both say espresso lol",
        "tea rooibos (no caffeine) in square with triangle scratched underneath. round tin = black breakfast. ignore lids i swapped them to fit. Rob decaf coffee bag separate by grinder, no spare filter.",
        "Rob decaf BEANS last time in round tin, roaster triangle mark on bag. the tins that both say espresso are tea acct. old breakfast tin might have been square before swap.",
    ),
    (
        "map_print",
        "map distance bar wrong on paper after printing. which setting did we use?",
        "PDF marked actual size. print driver “fit to page” shrank on A4, then measure from page borders wrong too. reprint 100%. old trail lengths in footer are pre-detour. bar on map still drawn at fixed scale.",
        "screen map zoom changes bar automatically, compare after zoom stops. ad says fit to page, that's website help not PDF print setup. route reroute highlighted yellow. use fixed PDF for paper.",
    ),
    (
        "bus_luggage",
        "cello too big overhead on long coach, do they have place under? hard case already",
        "coach long journey. big instruments hard case in hold under bus. get luggage tag at check-in. no empty seat promised. school trip plan has drawing of belted cello, ours isn't that van.",
        "school transit minibus: no luggage hold. cello belted on empty seat behind driver, overhead thin shelf for bags. group message calls it coach even though we booked smaller vehicle.",
    ),
    (
        "bike_locker",
        "station cage card worked yday now beep red. new month? do i need token?",
        "station cage pass reset first of month, expired midnight. renew at kiosk and tap to activate once. no token. receipt has unit no for lockers which confused me. shopping mall uses another thing.",
        "mall locker rejected usual station card, needs numbered token from security desk. Reader beep sounds same. Check if yesterday used cage at railway, card isn't faulty. mall steps at rear.",
    ),
    (
        "hotel_quiet_side",
        "linden room away from tram which side do i say? courtyard busy early note maybe breakfast",
        "Linden. tram tracks out front -> street rooms loud. ask courtyard floor3 if available. breakfast noise note about chairs being moved downstairs, not trams. no lift from 2 onward, ask M.",
        "courtyard breakfast room loud till 9, eat street side if quiet breakfast wanted. front facing tram avenue still, note 'quieter' applies dining room inside after rush, not guest rooms.",
    ),
    (
        "paper_ticket",
        "arena conf badge only phone pic ok? QR in mail too. want skip prnt queue",
        "arena conference reg: physical printed badge at entrance. phone photo NO. QR from mail pulls your booking at printer desk. Public tour code was scan at door. Walk round kiosk in lobby.",
        "arena tour ticket QR can show on screen no paper. conference badges picked up next desk. photo of tour badge in old mail shows arena logo so probably looked like same booking.",
    ),
    (
        "passport_collection",
        "passport ready text, do i need old paper stub for pickup? got ID",
        "office pickup: Passport, bring paper receipt + current ID. SMS only told ready. case no on both, appointment staff said keep slip. permit desk opposite takes phone codes may be why I wrote SMS.",
        "council permit desk: SMS confirmation code and ID. no need deposit slip unless asking repayment. “document ready” same text wording as passport. collect permit from window B.",
    ),
    (
        "moved_appointment",
        "housing hearing 3 june or 11? two dates, which one do i actually go in for",
        "Board letter got 14/4. 3 June hearing scratched/vacated. replacement 11/6 10:10 room C. write in calendar. 3rd still in older PDF; travel earlier then changed. check statement deadline note separately.",
        "Housing board statements due 3 June. paper says hearing 11 June too but that's not date for handing forms in. Clerk wants statement email rather than coming in. calendar doc got both entries.",
    ),
    (
        "membership_paused",
        "gym freeze july end date moves? said one month but is it just card off",
        "G-671 gym. Freeze month of July shifts contract finish +1mo. DD restarts Aug, swipe off July. I wrote expiry same in July notes before email. guest card separately still ends original date.",
        "guest pass locked during repairs. access freeze doesn't extend its printed expiry. Contract freeze email belongs to full membership, guest card tagged G too. ask desk about week it stayed shut.",
    ),
    (
        "meter_photo",
        "utility reading put little red no in too? kitchen photo 5 black then red 7",
        "meter submit use FIVE black digits, drop red fraction. mark read actual. red wheel 7 noted for our leak check only. image cropped old number on last bill in corner.",
        "leak watch: red digits are the useful bit for tiny movement with taps closed. note both readings an hour apart. Utility submission box only black digits so keep tiny number in log.",
    ),
    (
        "storage_renewal",
        "s40 locker another week with bag in it. do i have to empty then book again",
        "S-40 storage kiosk extend BEFORE collect time, keep same slot and PIN. once expired needs staff handover. current deadline shifted by daylight saving? app says Sun at noon, trust screen.",
        "station DAY locker no online overnight extension; take bag out at closing and ask attendant for long-stay slot. locker no 40 too but station receipt pink and code starts D.",
    ),
    (
        "recorded_minutes",
        "may minutes the ok-to-share file, which folder? got one with peoples names in it",
        "May residents mins signed off. Shared/Committee/Published copy. leave _draft internal (speaker names still in there). shortcut to May on my desktop points old version so don't just forward.",
        "May working minutes _draft in Committee root. send corrections to secretary, names still needed for review. copied heading “approved minutes” from template but May hasn't been marked approved in this folder.",
    ),
    (
        "backup_card",
        "awards photos only copy. safe erase 04 or 40? transfer stuck",
        "SD04 awards original only; laptop copy died at frame37. slide lock now, do NOT format till verify second copy. SD40 rehearsal is the one cleared. orange tape ripped so read writing on card.",
        "SD40 rehearsals copied twice and cleared for format. scan receipt in job folder says 04 because awards invoice attached. some clip thumbnails identical stage background, use card number.",
    ),
    (
        "subtitle_version",
        "file for cut that starts talking straight away. b or a? festival",
        "festival Cut B first frame interview (no opening tune) use captions_B.srt. Cut A music 9 sec delay. Uploaded A first by mistake, screening folder updated later. check suffix not timestamp.",
        "online trailer takes captions_A.srt because opens on music THEN person. Festival name in filename but made for web. interview is same excerpt so preview thumbnails won't tell you.",
    ),
    (
        "catalogue_cover",
        "print shop wants what separate upload for zine 804? inside already saved",
        "804 portal send COVER separately front-spine-back in one file. interior 24p no cover as p1, remove old fake sheet. Stapled sample had cover in same print PDF. email order no typo 840 in subject.",
        "stapled at home: put cover as first page of combined duplex job, no spine. invoice 804 label in folder refers to bound print run though. sample has some pages blank for margins.",
    ),
    (
        "studio_mic",
        "headphones too loud but leave voice file level alone, which knob in booth?",
        "record booth turn little MONITOR knob down. fader goes into voice recording, leave marks untouched. Headphone plug left jack. rehearsal mixer photo has “Phones” slider but not this board.",
        "presentation rehearsal mixer, Phones slider does headphone cue. Wall monitor knob only screen power. Voice track on other desk. 'studio setup' tab has both diagrams unfortunately.",
    ),
    (
        "lost_case",
        "black glasses box from lecture A staff found it. where'd it go front desk or cabinet",
        "msg from assistant: your black specs case in L&F drawer by circulation desk. lecture A found by volunteer. desk shuts six; lecture rooms shut earlier. bring own glasses to see label lol.",
        "black DISPLAY cases spare for exhibit in locked lecture A cabinet. not lost property. Volunteer moved these after lecture when clearing table. key belongs office by front desk.",
    ),
    (
        "cleaning_refill",
        "citrus spray refil pouch all into one bottle? said ready to use on other pack",
        "citrus concentrate measure 25 ml into half litre and fill w water as printed. big pouch makes ten, don't dump it all. clear unscented pack said ready-use, diff line. blue sprayer smells of lemon.",
        "unscented ready-to-use half litre pack pour entire lot into empty sprayer. citrus pouch near it is concentrate. old 'refill' labels generic so read variant before using.",
    ),
    (
        "sewing_zip",
        "canvas pouch zip 18 length includes tabs or jst metal tooth bits",
        "zip order 18 cm TEETH between stops. tabs past stops okay, get buried in seam. width of pouch pattern has another 18 drawn over lining; ignore for zip order. Need olive tape.",
        "lining mat cut 18 across folded incl fabric tabs. teeth shorter there. instruction labelled 'zip edge' because sewing lining there, seller measures zip between stops.",
    ),
    (
        "bench_warranty",
        "bench seat split DIY assembled, still warranty? they said no callout if self installed",
        "retailer bench split seat board warranty yes with home assembly, photos show joints done per directions. install co refused free visit, different agreement. Find receipt from June, not leftover slats quote.",
        "fitter terms no free visit for DIY build. If their crew installed, they'll return under installation cover. Seat board split warranty case goes to retailer; don't book paid visit before they answer.",
    ),
)

PERSONAL_NOTE_CANDIDATES = {
    note_id: note
    for label, _, relevant, alternative in CASES
    for note_id, note in ((label, relevant), (f"{label}_alternative", alternative))
}

PERSONAL_NOTE_QUERIES = tuple((query, label) for label, query, _, _ in CASES)
