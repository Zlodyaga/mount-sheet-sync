"""Farming tips of the rare sheet in German, French, Spanish and Portuguese, made from the English tip sentence by
sentence. Zone and creature names come from the game's tables (UiMap) and Wowhead tooltips (npc_names.json), the rest
is translated here by hand (machine-quality: worth a look from a native speaker). An English sentence that is not
known here stops the build, so a new tip cannot slip through untranslated."""
import re

LANGS = ("de", "fr", "es", "pt")

# fixed sentences; {z:ID} is a zone (UiMap ID), {n:Name} an English creature name — both put in the tip's language
FIXED = {
    "The mount is guaranteed.": {
        "de": "Das Reittier ist garantiert.",
        "fr": "La monture est garantie.",
        "es": "La montura está garantizada.",
        "pt": "A montaria é garantida."},
    "Loot once per warfront cycle for each character.": {
        "de": "Beute einmal pro Kriegsfront-Zyklus und Charakter.",
        "fr": "Butin une fois par cycle du front et par personnage.",
        "es": "Botín una vez por ciclo del frente y personaje.",
        "pt": "Saque uma vez por ciclo da frente e por personagem."},
    "Alliance only, and only while it holds the zone.": {
        "de": "Nur für die Allianz und nur, solange sie das Gebiet hält.",
        "fr": "Alliance uniquement, et seulement quand elle tient la zone.",
        "es": "Solo para la Alianza y solo mientras controla la zona.",
        "pt": "Só para a Aliança e só enquanto ela controla a zona."},
    "Horde only, and only while it holds the zone.": {
        "de": "Nur für die Horde und nur, solange sie das Gebiet hält.",
        "fr": "Horde uniquement, et seulement quand elle tient la zone.",
        "es": "Solo para la Horda y solo mientras controla la zona.",
        "pt": "Só para a Horda e só enquanto ela controla a zona."},
    "Appears while your faction holds the zone.": {
        "de": "Erscheint, solange deine Fraktion das Gebiet hält.",
        "fr": "Apparaît quand votre faction tient la zone.",
        "es": "Aparece mientras tu facción controla la zona.",
        "pt": "Aparece enquanto a sua facção controla a zona."},
    "Croz Bloodrage appears only while the Alliance holds the zone.": {
        "de": "{n:Croz Bloodrage} erscheint nur, solange die Allianz das Gebiet hält.",
        "fr": "{n:Croz Bloodrage} n'apparaît que si l'Alliance tient la zone.",
        "es": "{n:Croz Bloodrage} solo aparece mientras la Alianza controla la zona.",
        "pt": "{n:Croz Bloodrage} só aparece enquanto a Aliança controla a zona."},
    "Friendly: no fight needed.": {
        "de": "Freundlich: kein Kampf nötig.",
        "fr": "Amical : aucun combat nécessaire.",
        "es": "Amistoso: no hace falta luchar.",
        "pt": "Amigável: não é preciso lutar."},
    "Five Ephemeral Crystals appear in Azsuna from time to time: be the first to touch all five without dying or leaving the zone.": {
        "de": "In {z:630} erscheinen ab und zu fünf Flüchtige Kristalle: berühre als Erster alle fünf, ohne zu sterben oder die Zone zu verlassen.",
        "fr": "Cinq cristaux éphémères apparaissent de temps en temps ({z:630}) : soyez le premier à toucher les cinq sans mourir ni quitter la zone.",
        "es": "De vez en cuando aparecen cinco cristales efímeros en {z:630}: sé el primero en tocar los cinco sin morir ni salir de la zona.",
        "pt": "De vez em quando aparecem cinco Cristais Efêmeros em {z:630}: seja o primeiro a tocar os cinco sem morrer nem sair da zona."},
    "The portal Edge of Reality opens now and then in different places of Draenor and closes once somebody has entered.": {
        "de": "Das Portal „Rand der Realität“ öffnet sich ab und zu an verschiedenen Orten in {z:572} und schließt sich, sobald jemand hineingeht.",
        "fr": "Le portail « Frontière du réel » s'ouvre parfois en divers lieux de {z:572} et se ferme dès que quelqu'un y entre.",
        "es": "El portal «Filo de la Realidad» se abre a veces en distintos lugares de {z:572} y se cierra en cuanto alguien entra.",
        "pt": "O portal \"Gume da Realidade\" abre às vezes em lugares diferentes de {z:572} e fecha assim que alguém entra."},
    "The egg with the mount is inside.": {
        "de": "Das Ei mit dem Reittier liegt darin.",
        "fr": "L'œuf qui contient la monture est à l'intérieur.",
        "es": "El huevo con la montura está dentro.",
        "pt": "O ovo com a montaria está lá dentro."},
    "Appears rarely in the south of Darkshore (the Battle for Azeroth phase): calm it before others do.": {
        "de": "Erscheint selten im Süden von {z:62} (Phase von Battle for Azeroth): beruhige es, bevor es andere tun.",
        "fr": "Apparaît rarement au sud de la zone {z:62} (phase de Battle for Azeroth) : calmez-le avant les autres.",
        "es": "Aparece rara vez en el sur de {z:62} (fase de Battle for Azeroth): cálmalo antes que los demás.",
        "pt": "Aparece raramente no sul de {z:62} (fase de Battle for Azeroth): acalme-o antes dos outros."},
    "Appears every 2-8 hours.": {
        "de": "Erscheint alle 2-8 Stunden.",
        "fr": "Apparaît toutes les 2 à 8 heures.",
        "es": "Aparece cada 2-8 horas.",
        "pt": "Aparece a cada 2-8 horas."},
    "Take a picture of it with the SELFIE Camera MkII while not in combat with it.": {
        "de": "Fotografiere es mit der S.E.L.F.I.E.-Kamera 2.0, ohne mit ihm im Kampf zu sein.",
        "fr": "Photographiez-le avec l'appareil photo P.R.O.F.I.L. Mod.II sans être en combat avec lui.",
        "es": "Hazle una foto con la Cámara SELFI Mk. II sin estar en combate con él.",
        "pt": "Tire uma foto dele com a Câmera de S.E.L.F.I.E. 2.0 sem estar em combate com ele."},
    "Appears only while the mogu hold the Vale: \"Assault: The Warring Clans\".": {
        "de": "Erscheint nur, solange die Mogu im Tal sind: „Angriff: Die verfeindeten Klans“.",
        "fr": "Apparaît seulement quand les mogu tiennent le val : « Assaut : La guerre des clans ».",
        "es": "Aparece solo mientras los mogu dominan el valle: «Asalto: Clanes enfrentados».",
        "pt": "Aparece só enquanto os mogus dominam o vale: \"Ataque: os clãs em guerra\"."},
    "Then it comes about every 2 hours.": {
        "de": "Dann kommt sie etwa alle 2 Stunden.",
        "fr": "Il vient alors environ toutes les 2 heures.",
        "es": "Entonces viene más o menos cada 2 horas.",
        "pt": "Então vem mais ou menos a cada 2 horas."},
    "During \"The Black Empire\" or \"The Endless Swarm\" it does not come: no use waiting.": {
        "de": "Bei „Das Schwarze Imperium“ oder „Der unendliche Schwarm“ kommt sie nicht: Warten ist zwecklos.",
        "fr": "Pendant « L'Empire noir » ou « L'essaim infini », il ne vient pas : inutile d'attendre.",
        "es": "Durante «El Imperio Negro» o «El enjambre interminable» no viene: no sirve esperar.",
        "pt": "Durante \"o Império Negro\" ou \"enxame infinito\" não vem: não adianta esperar."},
    "The map of the Vale and the quest log show which assault is on once you enter the Vale.": {
        "de": "Welcher Angriff läuft, zeigen die Karte des Tals und das Questlog, sobald du das Tal betrittst.",
        "fr": "La carte du val et le journal de quêtes indiquent l'assaut en cours dès que vous entrez dans le val.",
        "es": "El mapa del valle y el registro de misiones muestran qué asalto hay en cuanto entras en el valle.",
        "pt": "O mapa do vale e o registro de missões mostram qual ataque está ativo assim que você entra no vale."},
    "The mogu come for half a week, only in the weeks when \"The Black Empire\" is in Uldum; the change is on Wednesday and Saturday in Europe, on Tuesday and Friday in America.": {
        "de": "Die Mogu kommen für eine halbe Woche und nur in den Wochen, in denen „Das Schwarze Imperium“ in Uldum ist; der Wechsel ist in Europa am Mittwoch und Samstag, in Amerika am Dienstag und Freitag.",
        "fr": "Les mogu viennent pour une demi-semaine, seulement les semaines où « L'Empire noir » est en Uldum ; le changement a lieu mercredi et samedi en Europe, mardi et vendredi en Amérique.",
        "es": "Los mogu vienen media semana, solo las semanas en que «El Imperio Negro» está en Uldum; el cambio es el miércoles y el sábado en Europa, el martes y el viernes en América.",
        "pt": "Os mogus vêm por meia semana, só nas semanas em que \"o Império Negro\" está em Uldum; a troca é na quarta e no sábado na Europa, na terça e na sexta na América."},
    "Use the Zan-Tien Lasso on the serpent: the Vale's mogu drop it rarely.": {
        "de": "Benutze das Lasso der Zan-Tien: die Mogu des Tals lassen es selten fallen.",
        "fr": "Utilisez le lasso zan-tien : les mogu du val le laissent rarement tomber.",
        "es": "Usa el lazo Zan-Tien: los mogu del valle lo sueltan rara vez.",
        "pt": "Use o Laço Zan-Tien: os mogus do vale o largam raramente."},
    "Appears only during \"Assault: The Warring Clans\".": {
        "de": "Erscheint nur während „Angriff: Die verfeindeten Klans“.",
        "fr": "Apparaît seulement pendant « Assaut : La guerre des clans ».",
        "es": "Aparece solo durante «Asalto: Clanes enfrentados».",
        "pt": "Aparece só durante \"Ataque: os clãs em guerra\"."},
    "Appears only during \"Assault: Aqir Unearthed\".": {
        "de": "Erscheint nur während „Angriff: Ausgegrabene Aqir“.",
        "fr": "Apparaît seulement pendant « Assaut : Aqir exhumés ».",
        "es": "Aparece solo durante «Asalto: Aqir desenterrados».",
        "pt": "Aparece só durante \"Ataque: os aqir desenterrados\"."},
    "Appears only during \"Assault: Amathet Advance\".": {
        "de": "Erscheint nur während „Angriff: Vorstoß der Amathet“.",
        "fr": "Apparaît seulement pendant « Assaut : Avancée amathet ».",
        "es": "Aparece solo durante «Asalto: Avance amathet».",
        "pt": "Aparece só durante \"Ataque: avanço Amatet\"."},
    "Appears rarely, in different places of Vol'dun.": {
        "de": "Erscheint selten, an verschiedenen Orten in {z:864}.",
        "fr": "Apparaît rarement, en divers lieux de {z:864}.",
        "es": "Aparece rara vez, en distintos lugares de {z:864}.",
        "pt": "Aparece raramente, em lugares diferentes de {z:864}."},
    "Feed it Seaside Leafy Greens Mix, sold by the tortollans of Kul Tiras and Zandalar.": {
        "de": "Füttere es mit Gemischtem grünen Küstenblattgemüse, das die Tortollaner in Kul Tiras und Zandalar verkaufen.",
        "fr": "Donnez-lui un mélange de légumes de la mer, vendu par les Tortollans de Kul Tiras et de Zandalar.",
        "es": "Dale mezcla de lechugas costeras, que venden los tortolianos de Kul Tiras y Zandalar.",
        "pt": "Dê a ele Mix de Folhas Verdes Litorâneas, vendido pelos tortollanos de Kul Tiraz e Zandalar."},
    "Appears in different places of Uldum (the Battle for Azeroth phase).": {
        "de": "Erscheint an verschiedenen Orten in {z:1527} (Phase von Battle for Azeroth).",
        "fr": "Apparaît en divers lieux de la zone {z:1527} (phase de Battle for Azeroth).",
        "es": "Aparece en distintos lugares de {z:1527} (fase de Battle for Azeroth).",
        "pt": "Aparece em lugares diferentes de {z:1527} (fase de Battle for Azeroth)."},
    "Feed it Gersahl Greens once a day, seven days.": {
        "de": "Füttere es sieben Tage lang einmal am Tag mit Gersahlblättern.",
        "fr": "Donnez-lui un légume de Gersahl une fois par jour, sept jours.",
        "es": "Dale verduras Gersahl una vez al día, siete días.",
        "pt": "Dê a ela Folhas de Gersahl uma vez por dia, sete dias."},
    "Flies in the south-east of Bastion.": {
        "de": "Fliegt im Südosten von {z:1533}.",
        "fr": "Vole au sud-est de la zone {z:1533}.",
        "es": "Vuela en el sureste de {z:1533}.",
        "pt": "Voa no sudeste de {z:1533}."},
    "Take the buff at the Ancient Memorial nearby, reach it with a Skystrider Glider, soothe it, talk to it and win the fight.": {
        "de": "Hole dir den Stärkungszauber am alten Denkmal in der Nähe, erreiche es mit einem Himmelsschreitergleiter, beruhige es, sprich es an und gewinne den Kampf.",
        "fr": "Prenez l'amélioration au mémorial ancien tout proche, rejoignez-le avec un planeur marcheciel, apaisez-le, parlez-lui et gagnez le combat.",
        "es": "Toma la mejora en el monumento antiguo cercano, alcánzalo con un planeador zancudo volador, cálmalo, háblale y gana el combate.",
        "pt": "Pegue o bônus no memorial antigo ali perto, alcance-o com um Planador Navestruz, acalme-o, fale com ele e vença a luta."},
    "Appears every 1-2 hours and is gone after 5 minutes.": {
        "de": "Erscheint alle 1-2 Stunden und ist nach 5 Minuten wieder weg.",
        "fr": "Apparaît toutes les 1 à 2 heures et disparaît au bout de 5 minutes.",
        "es": "Aparece cada 1-2 horas y desaparece a los 5 minutos.",
        "pt": "Aparece a cada 1-2 horas e some depois de 5 minutos."},
    "Bring her a gift on six different days: oats, a brush, horseshoes, water, a blanket, apples (details on Wowhead).": {
        "de": "Bring ihr an sechs verschiedenen Tagen ein Geschenk: Hafer, Bürste, Hufeisen, Wasser, Decke, Äpfel (Einzelheiten auf Wowhead).",
        "fr": "Apportez-lui un cadeau six jours différents : avoine, brosse, fers à cheval, eau, couverture, pommes (détails sur Wowhead).",
        "es": "Llévale un regalo en seis días distintos: avena, cepillo, herraduras, agua, manta, manzanas (detalles en Wowhead).",
        "pt": "Leve um presente a ela em seis dias diferentes: aveia, escova, ferraduras, água, manta, maçãs (detalhes no Wowhead)."},
    "Feed it ten Tasty Mawshrooms: they grow in Korthia.": {
        "de": "Füttere es mit zehn Leckeren Schlundpilzen: sie wachsen in {z:1961}.",
        "fr": "Donnez-lui dix délicieux champignantres : ils poussent dans la zone {z:1961}.",
        "es": "Dale diez champifauces sabrosos: crecen en {z:1961}.",
        "pt": "Dê a ele dez Gorjumelos Saborosos: crescem em {z:1961}."},
    "Wanders about Korthia, not every day.": {
        "de": "Streift durch {z:1961}, aber nicht jeden Tag.",
        "fr": "Se promène dans la zone {z:1961}, mais pas tous les jours.",
        "es": "Deambula por {z:1961}, pero no todos los días.",
        "pt": "Vagueia por {z:1961}, mas não todos os dias."},
    "Find and calm her on six different days, then talk to Tinybell (60.7, 21.9).": {
        "de": "Finde und beruhige sie an sechs verschiedenen Tagen und sprich dann mit Winzglocke (60,7, 21,9).",
        "fr": "Trouvez-la et rassurez-la six jours différents, puis parlez à Clochettine (60,7, 21,9).",
        "es": "Encuéntrala y cálmala en seis días distintos y luego habla con Campanita (60,7, 21,9).",
        "pt": "Encontre-a e acalme-a em seis dias diferentes e depois fale com Tilintim (60,7, 21,9)."},
    "Flies over the zone after the quests of his legend.": {
        "de": "Fliegt nach den Quests seiner Legende über der Zone.",
        "fr": "Vole au-dessus de la zone après les quêtes de sa légende.",
        "es": "Vuela sobre la zona tras las misiones de su leyenda.",
        "pt": "Voa sobre a zona depois das missões da sua lenda."},
    "Gather 500 skyshards from the zone's mobs, use them and reach him in the air (details on Wowhead).": {
        "de": "Sammle 500 Himmelssplitter von den Gegnern der Zone, benutze sie und erreiche ihn in der Luft (Einzelheiten auf Wowhead).",
        "fr": "Récupérez 500 éclats célestes sur les ennemis de la zone, utilisez-les et rejoignez-le dans les airs (détails sur Wowhead).",
        "es": "Reúne 500 fragmentos de cielo de los enemigos de la zona, úsalos y alcánzalo en el aire (detalles en Wowhead).",
        "pt": "Junte 500 estilhaços do céu dos inimigos da zona, use-os e alcance-o no ar (detalhes no Wowhead)."},
    "Loot once a day per character.": {
        "de": "Beute einmal am Tag pro Charakter.", "fr": "Butin une fois par jour et par personnage.",
        "es": "Botín una vez al día por personaje.", "pt": "Saque uma vez por dia por personagem."},
    "Each one gives loot once a day per character, so the row has no cooldown of its own.": {
        "de": "Jeder gibt einmal am Tag pro Charakter Beute, daher hat die Zeile keine eigene Abklingzeit.",
        "fr": "Chacun donne du butin une fois par jour et par personnage : la ligne n'a donc pas de délai propre.",
        "es": "Cada uno da botín una vez al día por personaje, así que la fila no tiene reutilización propia.",
        "pt": "Cada um dá saque uma vez por dia por personagem, então a linha não tem recarga própria."},
    "The mount always drops.": {
        "de": "Das Reittier fällt immer.", "fr": "La monture tombe toujours.",
        "es": "La montura siempre cae.", "pt": "A montaria sempre cai."},
    "The mount almost always drops.": {
        "de": "Das Reittier fällt fast immer.", "fr": "La monture tombe presque toujours.",
        "es": "La montura cae casi siempre.", "pt": "A montaria cai quase sempre."},
    "Appears during N'Zoth assaults.": {
        "de": "Erscheint während der Angriffe von N'Zoth.", "fr": "Apparaît pendant les assauts de N'Zoth.",
        "es": "Aparece durante los asaltos de N'Zoth.", "pt": "Aparece durante os ataques de N'Zoth."},
    "No cooldown: every kill is an attempt.": {
        "de": "Keine Abklingzeit: jeder Kill ist ein Versuch.", "fr": "Pas de délai : chaque victime est une tentative.",
        "es": "Sin reutilización: cada muerte es un intento.", "pt": "Sem recarga: cada abate é uma tentativa."},
    "Appears in several zones of Pandaria.": {
        "de": "Erscheint in mehreren Zonen von {z:424}.", "fr": "Apparaît dans plusieurs zones de {z:424}.",
        "es": "Aparece en varias zonas de {z:424}.", "pt": "Aparece em várias zonas de {z:424}."},
    "The three Warbringers look the same, each has its own direhorn; the addon tells them apart.": {
        "de": "Die drei sehen gleich aus, jeder hat sein eigenes Terrorhorn; das Addon unterscheidet sie.",
        "fr": "Les trois se ressemblent, chacun a sa propre corne-fourche ; l'addon les distingue.",
        "es": "Los tres parecen iguales, cada uno tiene su propio cuernoatroz; el accesorio los distingue.",
        "pt": "Os três parecem iguais, cada um tem seu próprio chifre-terror; o addon os distingue."},
    "No loot cooldown.": {
        "de": "Keine Abklingzeit für Beute.", "fr": "Pas de délai de butin.",
        "es": "Sin reutilización de botín.", "pt": "Sem recarga de saque."},
    "Four rares of Tanaan Jungle; the mount drops from any of them.": {
        "de": "Vier seltene Gegner im {z:534}; das Reittier fällt bei jedem von ihnen.",
        "fr": "Quatre monstres rares de {z:534} ; la monture tombe sur n'importe lequel.",
        "es": "Cuatro raros de {z:534}; la montura cae de cualquiera de ellos.",
        "pt": "Quatro raros de {z:534}; a montaria cai de qualquer um deles."},
    "Can also be bought from a vendor.": {
        "de": "Kann auch bei einem Händler gekauft werden.", "fr": "Peut aussi s'acheter chez un marchand.",
        "es": "También se puede comprar a un vendedor.", "pt": "Também pode ser comprada de um vendedor."},
    "Frostfire Ridge, appears rarely.": {
        "de": "{z:525}, erscheint selten.", "fr": "{z:525}, apparaît rarement.",
        "es": "{z:525}, aparece rara vez.", "pt": "{z:525}, aparece raramente."},
    "Nagrand (Draenor), appears once in many hours.": {
        "de": "{z:550} (Draenor), erscheint nur alle paar Stunden.", "fr": "{z:550} (Draenor), apparaît une fois toutes les nombreuses heures.",
        "es": "{z:550} (Draenor), aparece una vez cada muchas horas.", "pt": "{z:550} (Draenor), aparece uma vez a cada muitas horas."},
    "Gorgrond, appears once in many hours.": {
        "de": "{z:543}, erscheint nur alle paar Stunden.", "fr": "{z:543}, apparaît une fois toutes les nombreuses heures.",
        "es": "{z:543}, aparece una vez cada muchas horas.", "pt": "{z:543}, aparece uma vez a cada muitas horas."},
    "Talador, appears once in many hours.": {
        "de": "{z:535}, erscheint nur alle paar Stunden.", "fr": "{z:535}, apparaît une fois toutes les nombreuses heures.",
        "es": "{z:535}, aparece una vez cada muchas horas.", "pt": "{z:535}, aparece uma vez a cada muitas horas."},
    "Shadowmoon Valley (Draenor), appears once in many hours.": {
        "de": "{z:539} (Draenor), erscheint nur alle paar Stunden.", "fr": "{z:539} (Draenor), apparaît une fois toutes les nombreuses heures.",
        "es": "{z:539} (Draenor), aparece una vez cada muchas horas.", "pt": "{z:539} (Draenor), aparece uma vez a cada muitas horas."},
    "Flies around the Storm Peaks, appears every 6-24 hours (Vyragosa may come instead).": {
        "de": "Fliegt über die {z:120}, erscheint alle 6-24 Stunden (stattdessen kann {n:Vyragosa} kommen).",
        "fr": "Vole autour des {z:120}, apparaît toutes les 6 à 24 heures ({n:Vyragosa} peut venir à sa place).",
        "es": "Vuela por {z:120}, aparece cada 6-24 horas (en su lugar puede venir {n:Vyragosa}).",
        "pt": "Voa por {z:120}, aparece a cada 6-24 horas ({n:Vyragosa} pode vir no lugar)."},
    "Flies around Deepholm; appears every few hours, you have to mount it and win.": {
        "de": "Fliegt über {z:207}; erscheint alle paar Stunden, man muss ihn besteigen und besiegen.",
        "fr": "Vole au-dessus du {z:207} ; apparaît toutes les quelques heures, il faut le chevaucher et gagner.",
        "es": "Vuela por {z:207}; aparece cada pocas horas, hay que montarlo y vencer.",
        "pt": "Voa por {z:207}; aparece a cada poucas horas, é preciso montá-lo e vencer."},
    "First find a camel figurine in Uldum (it appears rarely, in different places): it takes you to Dormus.": {
        "de": "Zuerst eine Kamelfigur in {z:249} finden (erscheint selten und an verschiedenen Orten): sie bringt dich zu {n:Dormus the Camel-Hoarder}.",
        "fr": "Trouver d'abord une figurine de chameau en {z:249} (rare, à divers endroits) : elle vous emmène chez {n:Dormus the Camel-Hoarder}.",
        "es": "Primero hay que encontrar una figurilla de camello en {z:249} (aparece rara vez y en distintos lugares): te lleva con {n:Dormus the Camel-Hoarder}.",
        "pt": "Primeiro encontre uma estatueta de camelo em {z:249} (aparece raramente, em lugares diferentes): ela leva você até {n:Dormus the Camel-Hoarder}."},
    "Swims around Vashj'ir (Shimmering Expanse, Abyssal Depths), appears every few hours.": {
        "de": "Schwimmt durch {z:203} ({z:205}, {z:204}), erscheint alle paar Stunden.",
        "fr": "Nage dans {z:203} ({z:205}, {z:204}), apparaît toutes les quelques heures.",
        "es": "Nada por {z:203} ({z:205}, {z:204}), aparece cada pocas horas.",
        "pt": "Nada por {z:203} ({z:205}, {z:204}), aparece a cada poucas horas."},
    "Vale of Eternal Blossoms (the Pandaria phase): a Sky Crystal made of 10 Skyshards, dropped by the Vale's mobs, takes down her shield.": {
        "de": "{z:390} (Pandaria-Phase): ein Himmelskristall (Sky Crystal) aus 10 Himmelssplittern (Skyshard) von den Gegnern des Tals nimmt ihr den Schild.",
        "fr": "{z:390} (phase de Pandarie) : un cristal céleste (Sky Crystal) fait de 10 éclats célestes (Skyshard), lâchés par les monstres du val, brise son bouclier.",
        "es": "{z:390} (fase de Pandaria): un cristal celeste (Sky Crystal) hecho de 10 fragmentos celestes (Skyshard), que sueltan los enemigos del valle, le quita el escudo.",
        "pt": "{z:390} (fase de Pandária): um cristal celeste (Sky Crystal) feito de 10 fragmentos celestes (Skyshard), que os inimigos do vale deixam cair, tira o escudo dela."},
    "Alliance only.": {"de": "Nur für die Allianz.", "fr": "Alliance uniquement.", "es": "Solo para la Alianza.", "pt": "Só para a Aliança."},
    "Horde only.": {"de": "Nur für die Horde.", "fr": "Horde uniquement.", "es": "Solo para la Horda.", "pt": "Só para a Horda."},
    "The cave entrance is at the point.": {
        "de": "Der Höhleneingang ist am Punkt.", "fr": "L'entrée de la grotte est au point indiqué.",
        "es": "La entrada de la cueva está en el punto.", "pt": "A entrada da caverna fica no ponto."},
    "It has to be summoned (details on Wowhead).": {
        "de": "Er muss beschworen werden (Details auf Wowhead).", "fr": "Il faut l'invoquer (détails sur Wowhead).",
        "es": "Hay que invocarlo (detalles en Wowhead).", "pt": "É preciso invocá-lo (detalhes no Wowhead)."},
    "Grows out of a Rapidly Growing Mushroom (details on Wowhead).": {
        "de": "Wächst aus einem {n:Rapidly Growing Mushroom} (Details auf Wowhead).",
        "fr": "Sort d'un {n:Rapidly Growing Mushroom} (détails sur Wowhead).",
        "es": "Sale de un {n:Rapidly Growing Mushroom} (detalles en Wowhead).",
        "pt": "Cresce de um {n:Rapidly Growing Mushroom} (detalhes no Wowhead)."},
    "Ardenweald: appears after a short quest chain (details on Wowhead).": {
        "de": "{z:1565}: erscheint nach einer kurzen Questreihe (Details auf Wowhead).",
        "fr": "{z:1565} : apparaît après une courte suite de quêtes (détails sur Wowhead).",
        "es": "{z:1565}: aparece tras una breve cadena de misiones (detalles en Wowhead).",
        "pt": "{z:1565}: aparece depois de uma curta série de missões (detalhes no Wowhead)."},
    "The Theater of Pain champions in Maldraxxus come out to the arena in turn; the mount drops from any of them.": {
        "de": "Die Champions des Theaters der Schmerzen in {z:1536} betreten nacheinander die Arena; das Reittier fällt bei jedem von ihnen.",
        "fr": "Les champions du Théâtre de la Souffrance à {z:1536} entrent tour à tour dans l'arène ; la monture tombe sur n'importe lequel.",
        "es": "Los campeones del Teatro del Dolor en {z:1536} salen a la arena por turnos; la montura cae de cualquiera de ellos.",
        "pt": "Os campeões do Teatro da Dor em {z:1536} entram na arena um após o outro; a montaria cai de qualquer um deles."},
    "Drops only while the construct Neena is your active companion (Necrolords).": {
        "de": "Fällt nur, solange das Konstrukt Neena dein aktiver Begleiter ist (Nekrolords).",
        "fr": "Tombe seulement si la construction Neena est votre compagnon actif (Nécro-seigneurs).",
        "es": "Solo cae si el ensamblaje Neena es tu compañero activo (Necroseñores).",
        "pt": "Só cai enquanto o constructo Neena for seu companheiro ativo (Necrossenhores)."},
    "Comes only when summoned with a lure (Aurelid Lure; details on Wowhead).": {
        "de": "Kommt nur, wenn er mit einem Köder beschworen wird (Aurelid Lure; Details auf Wowhead).",
        "fr": "Ne vient que s'il est invoqué avec un appât (Aurelid Lure ; détails sur Wowhead).",
        "es": "Solo aparece si se invoca con un cebo (Aurelid Lure; detalles en Wowhead).",
        "pt": "Só aparece quando invocado com uma isca (Aurelid Lure; detalhes no Wowhead)."},
    "Appears on the Isle of Dorn now and then.": {
        "de": "Erscheint ab und zu auf der {z:2248}.",
        "fr": "Apparaît de temps en temps sur l'{z:2248}.",
        "es": "Aparece de vez en cuando en {z:2248}.",
        "pt": "Aparece de vez em quando em {z:2248}."},
    "Only a Storm Vessel breaks the shield: it is made of 10 Crackling Shards, a rare drop from the creatures of the isle.": {
        "de": "Den Schild bricht nur ein Sturmgefäß: Es entsteht aus 10 Knisternden Splittern, die Kreaturen der Insel selten fallen lassen.",
        "fr": "Seul un Réceptacle de tempête brise le bouclier : il se fabrique avec 10 Éclats crépitants, butin rare des créatures de l'île.",
        "es": "Solo un Receptáculo de tormenta rompe el escudo: se hace con 10 Fragmentos crepitantes, botín raro de las criaturas de la isla.",
        "pt": "Só um Receptáculo de Tempestade quebra o escudo: ele é feito com 10 Fragmentos Estalantes, saque raro das criaturas da ilha."},
    "The mount can drop only to the one who broke the shield.": {
        "de": "Das Reittier kann nur bekommen, wer den Schild gebrochen hat.",
        "fr": "Seul celui qui a brisé le bouclier peut obtenir la monture.",
        "es": "La montura solo le puede caer a quien rompió el escudo.",
        "pt": "A montaria só pode cair para quem quebrou o escudo."},
    "Appears only while the hunt for shadehounds is on in the Beastwarrens (about once in two weeks, for half a week): kill six packs of them there first.": {
        "de": "Erscheint nur, solange im Bestienlabyrinth die Jagd auf Schemenhunde läuft (etwa alle zwei Wochen, für eine halbe Woche): Besiege dort zuerst sechs Rudel.",
        "fr": "Apparaît seulement pendant la chasse aux molosses d'ombre dans les Terriers (environ une fois toutes les deux semaines, pendant une demi-semaine) : tuez-y d'abord six meutes.",
        "es": "Aparece solo mientras hay caza de canes de sombras en las Madrigueras de las Bestias (más o menos cada dos semanas, media semana): mata allí antes seis manadas.",
        "pt": "Só aparece durante a caça aos canazes-sombra nas Galerias Ferais (mais ou menos a cada duas semanas, por meia semana): mate antes seis matilhas por lá."},
    "Appears when Beledar darkens: every three hours.": {
        "de": "Erscheint, wenn Beledar sich verdunkelt: alle drei Stunden.",
        "fr": "Apparaît quand Beledar s'assombrit : toutes les trois heures.",
        "es": "Aparece cuando Beledar se oscurece: cada tres horas.",
        "pt": "Aparece quando Beledar escurece: a cada três horas."},
    "Loot once a week per character.": {
        "de": "Beute einmal pro Woche und Charakter.",
        "fr": "Butin une fois par semaine et par personnage.",
        "es": "Botín una vez por semana y personaje.",
        "pt": "Saque uma vez por semana por personagem."},
    "It has to be summoned: five players pull the five Inconspicuous Levers around the Ringing Deeps within about 10 seconds; it appears at the lake a minute later.": {
        "de": "Er muss beschworen werden: fünf Spieler ziehen innerhalb von etwa 10 Sekunden die fünf Hebel (Inconspicuous Lever) in den {z:2214}; eine Minute später erscheint er am See.",
        "fr": "Il faut l'invoquer : cinq joueurs actionnent les cinq leviers (Inconspicuous Lever) des {z:2214} en 10 secondes environ ; il apparaît au lac une minute plus tard.",
        "es": "Hay que invocarlo: cinco jugadores accionan las cinco palancas (Inconspicuous Lever) de {z:2214} en unos 10 segundos; aparece en el lago un minuto después.",
        "pt": "É preciso invocá-lo: cinco jogadores puxam as cinco alavancas (Inconspicuous Lever) de {z:2214} em cerca de 10 segundos; ele aparece no lago um minuto depois."},
    "An item that starts a quest drops; the mount is its reward.": {
        "de": "Es fällt ein Gegenstand, der eine Quest startet; das Reittier ist die Belohnung.",
        "fr": "Le butin est un objet qui lance une quête ; la monture en est la récompense.",
        "es": "Cae un objeto que inicia una misión; la montura es la recompensa.",
        "pt": "Cai um item que inicia uma missão; a montaria é a recompensa."},
    "An egg drops: the mount hatches from it in three days.": {
        "de": "Es fällt ein Ei: Nach drei Tagen schlüpft daraus das Reittier.",
        "fr": "Le butin est un œuf : la monture en sort au bout de trois jours.",
        "es": "Cae un huevo: a los tres días sale de él la montura.",
        "pt": "Cai um ovo: em três dias a montaria sai dele."},
    "Do not kill it: weaken it, mount it and hold on, the loot comes into your bags by itself.": {
        "de": "Nicht töten: schwächen, aufsteigen und oben bleiben, die Beute landet von selbst in den Taschen.",
        "fr": "Ne le tuez pas : affaiblissez-le, montez dessus et tenez bon, le butin arrive tout seul dans vos sacs.",
        "es": "No hay que matarlo: debilítalo, móntalo y aguanta, el botín llega solo a las bolsas.",
        "pt": "Não é para matar: enfraqueça-o, monte nele e aguente firme, o saque vai sozinho para as bolsas."},
    "Comes together with Iska, Outrider of Ruin: now and then, after other rares of the zone are killed.": {
        "de": "Erscheint zusammen mit {n:Iska, Outrider of Ruin}: ab und zu, nachdem andere seltene Gegner der Zone getötet wurden.",
        "fr": "Apparaît avec {n:Iska, Outrider of Ruin} : de temps en temps, après la mort d'autres monstres rares de la zone.",
        "es": "Aparece junto con {n:Iska, Outrider of Ruin}: de vez en cuando, después de matar a otros raros de la zona.",
        "pt": "Aparece junto com {n:Iska, Outrider of Ruin}: de vez em quando, depois que outros raros da zona são mortos."},
    "The mount drops from it, not from its rider: loot it at once, the corpse is soon gone.": {
        "de": "Das Reittier fällt bei ihm selbst, nicht beim Reiter: sofort plündern, die Leiche verschwindet bald.",
        "fr": "La monture tombe sur lui, pas sur son cavalier : fouillez-le tout de suite, le corps disparaît vite.",
        "es": "La montura cae de él, no de su jinete: despójalo enseguida, el cadáver desaparece pronto.",
        "pt": "A montaria cai dele, não do cavaleiro: saqueie na hora, o corpo some logo."},
    "The chance is not published, this is an estimate.": {
        "de": "Die Chance ist nicht veröffentlicht, das ist eine Schätzung.",
        "fr": "La probabilité n'est pas publiée, c'est une estimation.",
        "es": "La probabilidad no se ha publicado, es una estimación.",
        "pt": "A chance não foi divulgada, é uma estimativa."},
}

# the covenants, as the game calls them (table Covenant)
COVENANTS = {
    "Kyrian": {"de": "Kyrianer", "fr": "Kyrians", "es": "Kyrianos", "pt": "Kyrianos"},
    "Venthyr": {"de": "Venthyr", "fr": "Venthyrs", "es": "Venthyr", "pt": "Venthyr"},
    "Night Fae": {"de": "Nachtfae", "fr": "Faë nocturnes", "es": "Sílfides nocturnas", "pt": "Feérios Noturnos"},
    "Necrolord": {"de": "Nekrolords", "fr": "Nécro-seigneurs", "es": "Necroseñores", "pt": "Necrolordes"},
}

# sentences with a number, a zone or creature names in them
TEMPLATES = [
    (r"A rare in (?P<zone>.+?), at (?P<x>[\d.]+), (?P<y>[\d.]+)\.", {
        "de": "Rar: {zone}, Punkt {x}, {y}.", "fr": "Rare : {zone}, point {x}, {y}.",
        "es": "Raro: {zone}, punto {x}, {y}.", "pt": "Raro: {zone}, ponto {x}, {y}."}),
    (r"A rare in (?P<zone>.+?), several spawn points\.", {
        "de": "Rar: {zone}, mehrere Fundorte.", "fr": "Rare : {zone}, plusieurs points d'apparition.",
        "es": "Raro: {zone}, varios puntos de aparición.", "pt": "Raro: {zone}, vários pontos de surgimento."}),
    (r"A rare in (?P<zone>.+?) during N'Zoth assaults; loot once a day per character\.", {
        "de": "Rar: {zone}, während der Angriffe von N'Zoth; Beute einmal am Tag pro Charakter.",
        "fr": "Rare : {zone}, pendant les assauts de N'Zoth ; butin une fois par jour et par personnage.",
        "es": "Raro: {zone}, durante los asaltos de N'Zoth; botín una vez al día por personaje.",
        "pt": "Raro: {zone}, durante os ataques de N'Zoth; saque uma vez por dia por personagem."}),
    (r"For the (?P<covenant>.+?) covenant only: others can neither start the event nor get the mount, but they can help in the fight\.", {
        "de": "Nur für den Pakt „{covenant}“: Andere können weder das Ereignis starten noch das Reittier bekommen, aber im Kampf helfen.",
        "fr": "Réservé à la congrégation « {covenant} » : les autres ne peuvent ni lancer l'évènement ni obtenir la monture, mais ils peuvent aider au combat.",
        "es": "Solo para la curia «{covenant}»: los demás no pueden iniciar el evento ni conseguir la montura, pero sí ayudar en el combate.",
        "pt": "Só para o pacto \"{covenant}\": os outros não podem iniciar o evento nem ganhar a montaria, mas podem ajudar na luta."}),
    (r"The event begins at (?P<x>[\d.]+), (?P<y>[\d.]+): escort your ally to the rare\.", {
        "de": "Das Ereignis beginnt bei {x}, {y}: Begleite deinen Verbündeten zum seltenen Gegner.",
        "fr": "L'évènement commence au point {x}, {y} : escortez votre allié jusqu'au monstre rare.",
        "es": "El evento empieza en {x}, {y}: escolta a tu aliado hasta el raro.",
        "pt": "O evento começa em {x}, {y}: escolte seu aliado até o raro."}),
    (r"Alliance: (?P<a>.+?), Horde: (?P<h>.+?)\.", {
        "de": "Allianz: {a}, Horde: {h}.", "fr": "Alliance : {a}, Horde : {h}.",
        "es": "Alianza: {a}, Horda: {h}.", "pt": "Aliança: {a}, Horda: {h}."}),
    (r"Drops from any rare of the zone \((?P<num>\d+) of them\)\.", {
        "de": "Fällt bei jedem seltenen Gegner der Zone (es gibt {num}).",
        "fr": "Tombe sur n'importe quel monstre rare de la zone (il y en a {num}).",
        "es": "Cae de cualquier raro de la zona (hay {num}).", "pt": "Cai de qualquer raro da zona (são {num})."}),
    (r"Drops from any rare of the isle \((?P<num>\d+) of them\), very rarely\.", {
        "de": "Fällt bei jedem seltenen Gegner der Insel (es gibt {num}), sehr selten.",
        "fr": "Tombe sur n'importe quel monstre rare de l'île (il y en a {num}), très rarement.",
        "es": "Cae de cualquier raro de la isla (hay {num}), muy rara vez.",
        "pt": "Cai de qualquer raro da ilha (são {num}), muito raramente."}),
    (r"Drops from the zone's common mobs \((?P<num>\d+) kinds\), e\.g\. (?P<list>.+?)\.", {
        "de": "Fällt bei gewöhnlichen Gegnern der Zone ({num} Arten), z. B. {list}.",
        "fr": "Tombe sur les monstres communs de la zone ({num} sortes), par ex. {list}.",
        "es": "Cae de los enemigos comunes de la zona ({num} tipos), p. ej. {list}.",
        "pt": "Cai dos inimigos comuns da zona ({num} tipos), por ex. {list}."}),
]
NAMES = {"a", "h", "list"}   # groups that hold creature names (a list: comma-separated)


def split(en):
    en = en.replace("e.g. ", "e.g.\0")
    return [s.replace("\0", " ") for s in re.split(r"(?<=[.!?])\s+", en.strip()) if s]


class Tips:
    def __init__(self, uimap, npc_names):
        self.uimap = uimap                       # lang -> {UiMap ID: name}
        self.zone_id = {}
        for i, n in uimap["en"].items():
            self.zone_id.setdefault(n, i)
        self.npc = {}                            # English creature name -> {lang: name}
        for v in npc_names.values():
            if v.get("en"):
                self.npc.setdefault(v["en"], v)

    def zone(self, en, lang):
        i = self.zone_id.get(en)
        if i is None:
            raise SystemExit("tip_l10n: unknown zone %r" % en)
        return self.uimap[lang].get(i) or en

    def creature(self, en, lang):
        v = self.npc.get(en)
        if v is None:
            raise SystemExit("tip_l10n: unknown creature %r" % en)
        return v.get(lang) or en

    def fill(self, text, lang):
        text = re.sub(r"\{z:(\d+)\}", lambda m: self.uimap[lang].get(int(m.group(1))) or self.uimap["en"][int(m.group(1))], text)
        return re.sub(r"\{n:([^}]+)\}", lambda m: self.creature(m.group(1), lang), text)

    def sentence(self, s, lang):
        if s in FIXED:
            return self.fill(FIXED[s][lang], lang)
        for pattern, out in TEMPLATES:
            m = re.fullmatch(pattern, s)
            if m:
                parts = {}
                for k, v in m.groupdict().items():
                    if k == "zone":
                        parts[k] = self.zone(v, lang)
                    elif k == "covenant":
                        parts[k] = COVENANTS[v][lang]
                    elif k in NAMES:
                        parts[k] = ", ".join(self.creature(x.strip(), lang) for x in v.split(", "))
                    else:
                        parts[k] = v
                return out[lang].format(**parts)
        raise SystemExit("tip_l10n: no translation for the sentence %r — add it to FIXED or TEMPLATES" % s)

    def translate(self, en):
        return {lang: " ".join(self.sentence(s, lang) for s in split(en)) for lang in LANGS}
