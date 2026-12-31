"""Regiones que no son texto corrido en «Claves del Yoga» (coordenadas en píxeles de la página a 300 ppp, página del PDF).

FIGURAS: (página PDF, (x0, y0, x1, y1), clase, alt, pie o None). clase: 'trazo' (dibujo a línea) o 'trama' (foto o medio tono).
CUADROS: (página PDF, caja, HTML). Tablas y llaves del original transcritas a mano mirando el escaneo.
BORRAR: rectángulos que se pintan de blanco en el recorte de una figura (texto vecino que entra en la caja).
Las cajas se detectaron por componentes conexas y se revisaron a ojo una por una.
"""


def _tabla(cab, filas, clase=''):
    c = ''.join(f'<th scope="col">{x}</th>' for x in cab)
    f = ''.join('<tr>' + ''.join(f'<td>{x}</td>' for x in fila) + '</tr>' for fila in filas)
    return (f'<div class="tabla"><table{clase}>' + (f'<thead><tr>{c}</tr></thead>' if cab else '') + f'<tbody>{f}</tbody></table></div>')


def _ratio(cab, filas):
    return _tabla(cab, filas, ' class="ritmo"')


FIGURAS = [
    (11, (908, 238, 1675, 821), 'trama', 'Dos retratos fotográficos: un maestro de barba blanca y un hombre de cabeza rapada que habla ante unos micrófonos', None),
    (35, (640, 2145, 1215, 2485), 'trazo', 'Mano que sostiene un mala, rosario de cuentas para repetir el mantra', None),
    (55, (493, 1028, 1333, 1860), 'trazo', 'Durga yantra: triángulos entrelazados dentro de un círculo y un loto, rodeados por un recinto cuadrado con cuatro puertas', 'Durga yantra'),
    (71, (180, 405, 1690, 2345), 'trazo', 'Esquema de la evolución de los elementos. Shiva tattwas: del macrocosmos, Parama-Shiva (Absoluto) y Shiva-Shakti (Consciencia Pura-Energía pura) proceden Ichchha (fuerza de la voluntad), Kriya (fuerza de la acción) y Gñana (fuerza del conocimiento). Vidya tattwas: Maya (fuerza de la ilusión) y los cinco kanchukas, fuerzas limitadoras (Kalaa, Vidya, Raga, Kaala, Niyati). Atma tattwas, el microcosmos: Purusha (alma individual) y Prakriti (fuerza creadora); de Prakriti, Buddhi (intelecto), Ahamkara (ego) y Chitta (memoria), con los diez indriyas (sentidos), Manas (pensamiento) y los cinco tanmatras (esencias sutiles), de los que salen los cinco tattwas (elementos)', None),
    (77, (841, 331, 1123, 610), 'trama', 'Símbolo del éter: círculo negro', 'Éter'),
    (77, (848, 974, 1118, 1283), 'trama', 'Símbolo del aire: hexágono', 'Aire'),
    (77, (826, 1801, 1128, 2066), 'trama', 'Símbolo del fuego: triángulo con el vértice hacia abajo', 'Fuego'),
    (78, (818, 225, 1129, 412), 'trazo', 'Símbolo del agua: media luna', 'Agua'),
    (78, (871, 1012, 1118, 1260), 'trama', 'Símbolo de la tierra: cuadrado', 'Tierra'),
    (80, (235, 215, 800, 1650), 'trazo', 'Figura humana con las zonas del cuerpo donde actúan los cinco pranas: udana en la cabeza, el cuello y las extremidades; prana en el pecho; samana en la zona del ombligo; apana en la pelvis, y vyana en todo el cuerpo', None),
    (85, (510, 550, 1580, 1535), 'trazo', 'Figura sentada en meditación con los canales sushumna, pingala e ida y los chakras rotulados de arriba abajo: sahasrara, ajna, vishuddhi, anahata, manipura, swadhisthana y muladhara', None),
    (87, (227, 256, 475, 1372), 'trazo', 'Los canales ida y pingala se cruzan en cada chakra a lo largo del canal central, sushumna', None),
    (90, (287, 1586, 757, 2418), 'trazo', 'Figura humana con los tres nudos psíquicos (granthis) señalados en la pelvis, el pecho y la cabeza', None),
    (92, (681, 439, 1373, 1138), 'trama', 'Mandala de muladhara chakra: loto de cuatro pétalos con un cuadrado, un triángulo invertido y un elefante', None),
    (93, (523, 1549, 1344, 2272), 'trama', 'Mandala de swadhisthana chakra: loto de seis pétalos con una luna creciente', None),
    (95, (532, 323, 1320, 1062), 'trama', 'Mandala de manipura chakra: loto de diez pétalos con un triángulo invertido', None),
    (96, (648, 940, 1417, 1702), 'trama', 'Mandala de anahata chakra: loto de doce pétalos con dos triángulos entrelazados en estrella de seis puntas', None),
    (97, (558, 1656, 1348, 2431), 'trama', 'Mandala de vishuddhi chakra: loto de dieciséis pétalos con un triángulo invertido y un círculo blanco', None),
    (99, (491, 364, 1393, 888), 'trama', 'Mandala de ajna chakra: loto de dos pétalos con un triángulo invertido y el signo OM', None),
    (100, (659, 1147, 1386, 1873), 'trama', 'Símbolo de bindu visarga: luna creciente sobre un disco negro', None),
    (102, (631, 1000, 1394, 1761), 'trama', 'Mandala de sahasrara chakra: loto de mil pétalos', None),
    (105, (760, 1114, 1091, 1441), 'trazo', 'Sol y luna unidos en un mismo rostro, rodeados de llamas', None),
    (121, (421, 990, 1397, 1731), 'trama', 'Flores de loto sobre el agua, en un óvalo', None),
    (134, (250, 620, 1730, 2505), 'trazo', 'Cuadro de los tipos de meditación. Activa: Karma Yoga; algunas prácticas Bhaktis, Bhajan, etc. Estática, saguna o sakara (con cualidad o forma): mantra, símbolo psíquico, yantra, mandala, ishta devata, chakras, respiración, etc. Estática, nirguna o nirakara (sin cualidad o sin forma): meditación vedantina, meditación sobre los Mahavakyas, meditación sobre el Pranava (OM) y meditación sobre ideas abstractas como la infinitud, la eternidad, el Absoluto, el Ser, etc.', None),
    (151, (260, 1175, 1677, 1786), 'trazo', 'Lota, recipiente con pico largo, y una persona que se vierte agua por una fosa nasal con la cabeza inclinada', None),
    (154, (375, 853, 1392, 1303), 'trazo', 'Respiración abdominal vista de perfil, tumbado: en la espiración el diafragma sube y el abdomen baja; en la inspiración el diafragma baja y el abdomen se eleva', None),
    (175, (171, 1269, 1719, 2509), 'trazo', 'Las doce posiciones de la Salutación al Sol, en secuencia', None),
    (176, (273, 317, 368, 819), 'trazo', 'Pranamasana: de pie, con las palmas juntas ante el pecho', None),
    (176, (244, 1050, 470, 1611), 'trazo', 'Hasta uttanasana: de pie, brazos elevados y tronco arqueado hacia atrás', None),
    (176, (264, 1866, 471, 2266), 'trazo', 'Padahastasana: flexión hacia adelante, con las manos en el suelo junto a los pies', None),
    (177, (182, 337, 632, 647), 'trazo', 'Ashwa sanchalanasana: una pierna extendida hacia atrás, la otra flexionada entre las manos y la mirada al frente', None),
    (177, (186, 1110, 693, 1404), 'trazo', 'Parvatasana: manos y pies en el suelo y las caderas elevadas, en forma de montaña', None),
    (177, (190, 1838, 732, 1975), 'trazo', 'Ashtanganamaskara: pies, rodillas, manos, pecho y barbilla apoyados en el suelo, con las caderas elevadas', None),
    (178, (274, 344, 782, 624), 'trazo', 'Bhujangasana: boca abajo, con el tronco elevado sobre los brazos y la cabeza hacia atrás', None),
    (178, (271, 1210, 778, 1504), 'trazo', 'Parvatasana: manos y pies en el suelo y las caderas elevadas', None),
    (178, (273, 1875, 721, 2191), 'trazo', 'Ashwa sanchalanasana: una pierna adelantada entre las manos y la otra extendida hacia atrás', None),
    (179, (208, 431, 407, 822), 'trazo', 'Padahastasana: flexión hacia adelante, con las manos junto a los pies', None),
    (179, (190, 1111, 416, 1674), 'trazo', 'Hasta uttanasana: de pie, brazos elevados y tronco arqueado hacia atrás', None),
    (179, (214, 1948, 309, 2455), 'trazo', 'Pranamasana: de pie, con las palmas juntas ante el pecho', None),
    (181, (136, 679, 526, 1186), 'trazo', 'Posición 1: de pie con las palmas juntas ante el pecho y, luego, con los brazos extendidos hacia abajo', None),
    (181, (387, 1360, 1415, 1988), 'trazo', 'Posición 2: los brazos suben extendidos por delante hasta la vertical y el tronco se arquea hacia atrás', None),
    (182, (378, 314, 1645, 693), 'trazo', 'Posición 3: flexión del tronco en ángulo recto con los brazos al frente, manos entrelazadas por detrás y, por último, tronco junto a las piernas', None),
    (182, (418, 1457, 1581, 1922), 'trazo', 'Posición 4: una pierna extendida atrás con las manos en el suelo y, luego, con el tronco erguido y los brazos hacia arriba y atrás', None),
    (183, (202, 343, 810, 719), 'trazo', 'Posición 5: postura de la montaña', None),
    (183, (200, 931, 801, 1190), 'trazo', 'Posición 6: pies, rodillas, manos, pecho y barbilla en el suelo, con las caderas elevadas', None),
    (183, (200, 1285, 801, 1675), 'trazo', 'Posición 7: postura de la serpiente, con el tronco elevado y girado', None),
    (183, (205, 1872, 812, 2248), 'trazo', 'Posición 8: postura de la montaña', None),
    (184, (309, 349, 880, 900), 'trazo', 'Posición 9: una pierna adelantada y flexionada, la otra extendida atrás y los brazos elevados hacia atrás', None),
    (184, (312, 1050, 980, 1475), 'trazo', 'Posición 10: flexión hacia adelante cogiendo los tobillos y, luego, con los brazos elevados por detrás de la espalda', None),
    (184, (312, 1813, 1016, 2383), 'trazo', 'Posición 11: tronco en ángulo recto con los brazos al frente y, luego, erguido y arqueado hacia atrás con los brazos elevados', None),
    (185, (225, 330, 352, 768), 'trazo', 'Posición 12: de pie, con las palmas juntas ante el pecho', None),
    (188, (230, 594, 1850, 1966), 'trazo', 'Las doce posiciones de la Salutación a la Luna, numeradas del 1 al 12', None),
    (191, (206, 854, 1670, 1544), 'trazo', 'Viparita karani asana en cuatro pasos numerados, desde la posición tumbada hasta la postura final con las piernas en alto y las manos en las caderas', None),
    (193, (229, 1669, 1719, 2540), 'trazo', 'Sarvangasana paso a paso, de (1) a (4), y la postura final sobre los hombros con el cuerpo vertical', None),
    (196, (398, 1362, 1613, 2513), 'trazo', 'Cuatro variantes de la postura sobre los hombros: piernas abiertas, brazos a lo largo del cuerpo, brazos en el suelo y piernas en loto', None),
    (197, (224, 731, 1557, 1624), 'trazo', 'Shirshasana en pasos numerados, desde la posición de rodillas con los antebrazos en el suelo hasta la vertical sobre la cabeza', None),
    (200, (210, 936, 1761, 2024), 'trazo', 'Seis variantes de la postura sobre la cabeza, con distintas posiciones de las piernas y las manos', None),
    (201, (842, 653, 1013, 1656), 'trazo', 'Tadasana: de pie sobre las puntas de los pies, con los brazos estirados hacia arriba y las manos entrelazadas', None),
    (203, (185, 576, 1648, 1012), 'trazo', 'Halasana en tres pasos numerados y la postura final, con los pies en el suelo por detrás de la cabeza', None),
    (205, (638, 1879, 1256, 2186), 'trazo', 'Apanasana: tumbado boca arriba, con las rodillas abrazadas sobre el abdomen', None),
    (206, (166, 1400, 1829, 2113), 'trazo', 'Siete variantes de la postura del arado, con distintas posiciones de las piernas y los brazos', None),
    (207, (194, 500, 1694, 1356), 'trazo', 'Setu bandhasana desde la postura del arado, en pasos numerados (1), (2a), (2b) y (2c), y la postura final del puente', None),
    (209, (385, 534, 1465, 1196), 'trazo', 'Matsyasana: sentado con las piernas estiradas, tronco inclinado atrás sobre los codos y postura final con el pecho arqueado y la cabeza en el suelo', None),
    (211, (173, 1051, 1725, 1635), 'trazo', 'Seis variantes de la postura del pez', None),
    (212, (284, 827, 1788, 1755), 'trazo', 'Paschimottanasana en pasos numerados: sentado, con los brazos en alto, inclinado hacia adelante, y la postura final con el tronco sobre las piernas', None),
    (217, (134, 364, 1772, 1528), 'trazo', 'Once variantes de flexión hacia adelante, sentadas y de pie', None),
    (218, (318, 619, 1651, 978), 'trazo', 'Setu asana: sentado con las manos apoyadas por detrás y, luego, con la pelvis elevada y el cuerpo en puente', None),
    (219, (169, 710, 1704, 1433), 'trazo', 'Bhujangasana: tres fases de la elevación de la cabeza y el pecho, y la postura final de la cobra', None),
    (221, (1072, 1353, 1630, 1470), 'trazo', 'Relajación a): boca abajo, con la mejilla sobre las manos y los talones caídos hacia los lados', None),
    (221, (1078, 1643, 1620, 1752), 'trazo', 'Relajación b): boca abajo, con los brazos a lo largo de los costados', None),
    (221, (1061, 1925, 1665, 2027), 'trazo', 'Relajación c): boca abajo, con los brazos extendidos por delante de la cabeza', None),
    (222, (246, 1230, 1872, 1868), 'trazo', 'Seis variantes de la postura de la cobra', None),
    (223, (176, 715, 1545, 1027), 'trazo', 'Ardha shalabhasana: tumbado boca abajo y, luego, con una pierna estirada en alto', None),
    (224, (605, 314, 1488, 709), 'trazo', 'Shalabhasana completa: boca abajo, con las dos piernas estiradas en alto', None),
    (225, (175, 1430, 1684, 2194), 'trazo', 'Cinco variantes de la postura del saltamontes', None),
    (226, (273, 446, 1787, 968), 'trazo', 'Dhanurasana: boca abajo con las manos en los tobillos y, luego, con el tronco y las piernas elevados en arco', None),
    (228, (161, 332, 1809, 2304), 'trazo', 'Trece variantes de la postura del arco y de extensión hacia atrás', None),
    (229, (78, 301, 1640, 602), 'trazo', 'Shashankasana: sentado sobre los talones con la frente en el suelo, con los brazos extendidos hacia adelante y con los brazos hacia atrás', None),
    (230, (236, 884, 1742, 1934), 'trazo', 'Ardha matsyendrasana en pasos numerados y la postura final de torsión, vista por delante y por detrás', None),
    (233, (152, 368, 1673, 1780), 'trazo', 'Ocho variantes de rotación o de torsión espinal', None),
    (234, (378, 996, 1641, 1791), 'trazo', 'Uttihita trikonasana: (1) de pie con las piernas separadas y los brazos en cruz, (2) con el pie girado, y la postura final del triángulo', None),
    (236, (289, 364, 1796, 1646), 'trazo', 'Seis variantes de inclinación lateral, de pie y sentadas', None),
    (237, (473, 850, 1390, 1939), 'trazo', 'Vriksasana: de pie sobre una pierna con las palmas juntas en alto, en dos posiciones del pie flexionado', None),
    (239, (91, 332, 1730, 2125), 'trazo', 'Nueve variantes de equilibrio y posturas de estabilidad y fuerza', None),
    (241, (177, 967, 814, 1461), 'trazo', 'La mariposa: sentado con las plantas de los pies juntas y las rodillas moviéndose arriba y abajo', None),
    (241, (190, 1827, 915, 2377), 'trazo', 'Ejercicio 2: sentado, con el pie derecho sobre el muslo izquierdo y la mano presionando la rodilla', None),
    (242, (801, 569, 1295, 1193), 'trazo', 'Sukhasana: sentado con las piernas cruzadas y las manos sobre las rodillas', None),
    (243, (184, 307, 486, 724), 'trazo', 'Gñana mudra: índice doblado hacia la raíz del pulgar, con la palma hacia abajo sobre la rodilla', None),
    (243, (194, 920, 540, 1177), 'trazo', 'Chin mudra: el mismo gesto con la palma hacia arriba', None),
    (243, (620, 1618, 1249, 2285), 'trazo', 'Ardha siddhasana: sentado con las piernas cruzadas y las manos sobre las rodillas', None),
    (244, (735, 603, 1330, 1239), 'trazo', 'Siddhasana: sentado con un pie encajado entre el muslo y la pantorrilla, y las manos sobre las rodillas', None),
    (245, (696, 1803, 1215, 2455), 'trazo', 'Padmasana: postura del loto, con cada pie sobre el muslo contrario', None),
    (248, (451, 340, 1542, 539), 'trazo', 'Shavasana: tumbado boca arriba, con los brazos y las piernas ligeramente separados', None),
    (255, (635, 329, 1184, 996), 'trazo', 'Jalandhara bandha: sentado con las piernas cruzadas y la barbilla contra el pecho', None),
    (257, (1239, 414, 1583, 1305), 'trazo', 'Uddiyana bandha de pie: rodillas flexionadas, manos sobre los muslos y abdomen retraído', None),
    (257, (1095, 1831, 1658, 2529), 'trazo', 'Uddiyana bandha sentado: abdomen retraído, manos sobre las rodillas y barbilla contra el pecho', None),
    (260, (841, 1548, 1253, 2233), 'trazo', 'Maha bandha de perfil, con las zonas de la garganta, el abdomen y el perineo señaladas', None),
    (265, (1394, 1914, 1640, 2503), 'trazo', 'Padadirasana: sentado sobre los talones, con los brazos cruzados y las manos bajo las axilas', None),
    (269, (692, 1634, 1142, 2236), 'trazo', 'Nadi shodhana: sentado con las piernas cruzadas y una mano en la nariz', None),
    (270, (1544, 2039, 1873, 2520), 'trazo', 'Nasagra mudra, variante a): índice y corazón extendidos en el entrecejo', None),
    (271, (1337, 828, 1676, 1295), 'trazo', 'Nasagra mudra, variante b): índice y corazón replegados junto a la nariz', None),
    (277, (668, 578, 1181, 1152), 'trazo', 'Bhramari pranayama: sentado, con los dedos índices tapando los oídos y los codos abiertos', None),
    (282, (798, 735, 1276, 1397), 'trazo', 'Shambhavi mudra: rostro con la mirada dirigida al entrecejo', None),
    (289, (1081, 1638, 1668, 2377), 'trazo', 'Figura con tres centros señalados: mental en la frente, emocional en el pecho y vital en el vientre', None),
    (330, (624, 1493, 1271, 2102), 'trazo', 'Trataka: persona sentada ante una vela encendida a la altura de los ojos', None),
    (332, (686, 472, 1352, 1093), 'trazo', 'Trataka, fase avanzada: una línea une la llama de la vela con el entrecejo y la parte posterior de la cabeza', None),
    (332, (1421, 2078, 1712, 2494), 'trazo', 'Perfil de una cabeza con el recorrido de la contraimagen entre el entrecejo y la parte posterior', None),
    (333, (552, 1071, 1306, 1795), 'trama', 'Símbolo del mantra OM', None),
    (338, (708, 642, 1221, 1213), 'trazo', 'Bhramari pranayama: sentado, con los dedos índices tapando los oídos', None),
    (338, (718, 1683, 1201, 2308), 'trazo', 'Nadanusandhana asana: en cuclillas sobre un cojín, con los codos en las rodillas y los oídos tapados', None),
    (344, (768, 772, 1264, 1397), 'trazo', 'Primera fase de ajapa japa: figura sentada con el canal frontal entre el ombligo y la garganta', None),
    (346, (1285, 258, 1730, 816), 'trazo', 'Segunda fase: figura sentada con el canal frontal entre el ombligo y la garganta', None),
    (347, (168, 308, 616, 990), 'trazo', 'Quinta fase: figura de perfil con los chakras a lo largo de la columna, de muladhara a ajna', None),
    (347, (1203, 1412, 1639, 2082), 'trazo', 'Sexta fase: figura de perfil con el canal de la columna prolongado hasta sahasrara', None),
    (348, (754, 307, 1256, 1087), 'trazo', 'Séptima fase: figura de perfil con el circuito de arohan, por delante, y awarohan, por la columna', None),
]

BORRAR = {
    (193, 0): [(200, 1640, 1400, 1745)],
    (55, 0): [(480, 1800, 640, 1880)],
}

CUADROS = [
    (84, (250, 1435, 1780, 2550), _tabla(['Kosha', 'Cuerpo', 'Estado de consciencia relacionado'], [
        ['Annamaya kosha<br>(Envoltura de comida)', 'Sthula sharira<br>(Cuerpo denso o burdo)', 'Jagrat<br>(Dimensión consciente)<br>(Vigilia)'],
        ['Pranamaya kosha<br>(Envoltura de energía)<br><br>Manomaya kosha<br>(Envoltura mental)<br><br>Vigñanamaya kosha<br>(Envoltura de consciencia)',
         'Sukshma sharira<br>(Cuerpo sutil)', 'Swapna<br>(Dimensión subconsciente)<br>(Sueño con ensueño)'],
        ['Anandamaya kosha<br>(Envoltura de bienaventuranza)', 'Karana sharira<br>(Cuerpo causal)', 'Sushupti<br>(Dimensión inconsciente)<br>(Sueño profundo)'],
        ['Atman=Brahman', 'Atman=Brahman', 'Turiya<br>(Consciencia transcedental)']])),
    (103, (60, 400, 2598, 1480), _tabla(
        ['Chakra', 'Situación', 'Nº de pétalos', 'Color', 'Prana-vayu', 'Kosha', 'Tattwa', 'Tanmatra', 'Gñanendriya', 'Karmendriya', 'Glándulas endocrinas (correspond.)'], [
            ['Muladhara', 'Perineo. Cervix', 'Cuatro', 'Carmesí', 'Apana', 'Annamaya', 'Tierra (Prithivi)', 'Olfato', 'Nariz', 'Ano', 'Cuerpo perineal'],
            ['Swadhisthana', 'Cóccix', 'Seis', 'Rojo anaranjado', 'Vyana', 'Pranamaya', 'Agua (Apas)', 'Gusto', 'Lengua', 'Órg. sexuales. Sistema Urinario', 'Testiculos. Ovarios'],
            ['Manipura', 'Detrás del ombligo', 'Diez', 'Amarillo', 'Samana', 'Pranamaya', 'Fuego (Agni)', 'Vista', 'Ojos', 'Pies', 'Glándulas adrenales'],
            ['Anahata', 'Detrás del corazón', 'Doce', 'Azul', 'Prana', 'Manomaya', 'Aire (Vayu)', 'Tacto', 'Piel', 'Manos', 'Glándula timo'],
            ['Vishuddhi', 'Detrás de la garganta', 'Dieciseis', 'Morado', 'Udana', 'Vigñanamaya', 'Éter (Akasha)', 'Audición', 'Oido', 'Cuerdas vocales', 'Glándulas tiroides'],
            ['Ajna', 'Centro de la cabeza', 'Dos', 'Gris humo', 'los cinco', 'Vigñanamaya', 'Mente (Manas)', 'Mente', 'Mente', 'Mente', 'Glándula pineal'],
            ['Sahasrara', 'Zona superior de la cabeza', 'Mil (infinito)', 'Rojo o multicolor', 'más allá del prana', 'Anandamaya', 'más allá', 'más allá', 'más allá', 'más allá', 'Glándula pituitaria']],
        ' class="ancha"')),
    (106, (380, 825, 1740, 1530), _tabla([], [
        ['Nadi Ida<br>(Canal de la energía mental)', 'Fosa nasal izquierda (Swara lunar)<br>S. N. parasimpático<br>Hemisferio cerebral derecho'],
        ['Nadi Pingala<br>(Canal de la energía vital)', 'Fosa nasal derecha (Swara solar)<br>S. N. simpático<br>Hemisferio cerebral izquierdo']])),
    (110, (260, 1200, 1775, 2345), _tabla(['Ida', 'Pingala', 'Sushumna'], [
        ['Fosa nasal izquierda', 'Fosa nasal derecha', 'Equilibrio entre ambas fosas'],
        ['S. N. Parasimpático', 'S. N. Simpático', 'S. N. Central'], ['Manas Shakti', 'Prana Shakti', 'Kundalini Shakti'],
        ['Mental', 'Vital', 'Supramental'], ['Mente Subconsciente', 'Mente consciente', 'Mente insconsciente'],
        ['Intuición', 'Lógica', 'Sabiduría'], ['Femenino', 'Masculino', 'Andrógino'], ['Luna', 'Sol', 'Luz cósmica'],
        ['Frío', 'Calor', 'Templado'], ['Negativo', 'Positivo', 'Neutro'], ['Azul', 'Rojo', 'Amarillo'],
        ['Interior', 'Exterior', 'Centrado'], ['Pasivo', 'Activo', 'Equilibrado']])),
    (121, (150, 2140, 1720, 2470), '<p>Raja Yoga:</p>' + ''.join(f'<p class="item">• {x}</p>' for x in (
        'Ashtanga Yoga (sistema de Patanjali)', 'Dhyana Yoga (de acuerdo al “Bhagavad Gita”)', 'Mantra Yoga', 'Kundalini Yoga', 'Kriya Yoga'))),
    (123, (330, 185, 1570, 705), _tabla(['Psicología', 'Yoga'], [
        ['Mente consciente', 'Sthula - Dimensión burda.<br>Jagrat - Estado de vigilia.'],
        ['Mente subconsciente', 'Sukshma - Dimensión sutil.<br>Swapna - Estado de sueño.'],
        ['Mente inconsciente', 'Karana - Dimensión causal.<br>Sushupti - Estado de sueño profundo.']])),
    (127, (800, 1950, 1260, 2115), '<p>{ 6, 7 y 8: Samyama Yoga }</p>'),
    (143, (200, 1070, 1712, 1820), _tabla(['Ondas cerebrales', 'Ritmo cerebral', 'Estado de consciencia', 'Experimentado como'], [
        ['Beta', '13 - 30 c.p.s.', 'vigilia', 'consciencia externa'],
        ['Alfa', '8 - 12 c.p.s.', 'vigilia', 'consciencia interna<br>relajación profunda'],
        ['Theta', '4 - 7 c.p.s.', 'sueño', 'sueños, visiones<br>sueño consciente'],
        ['Delta', '0,5 - 4 c.p.s.', 'sueño profundo', 'inconsciencia<br>consciencia homogénea']])),
    (272, (330, 1885, 1110, 2160), _ratio(['Inspiración', 'Espiración'], [['1', '2'], ['5', '10'], ['6', '12'], ['7', '14 etc...']])),
    (273, (250, 1078, 1010, 1312), _ratio(['INS.', 'RET.', 'ESP.'], [['5', '10', '10'], ['6', '12', '12'], ['7', '14', '14 etc...']])),
    (273, (250, 2060, 1020, 2420), _ratio(['INS.', 'RET.', 'ESP.'], [
        ['1', '4', '2'], ['4', '16', '8'], ['5', '20', '10'], ['6', '24', '12'], ['7', '28', '14 etc...']])),
    (274, (230, 1455, 1200, 1815), _ratio(['INS.', 'RET.', 'ESP.', 'RV'], [
        ['1', '4', '2', '1'], ['4', '16', '8', '4'], ['5', '20', '10', '5'], ['6', '24', '12', '6'], ['7', '28', '14', '7 etc...']])),
    (275, (180, 385, 1200, 512), '<p>Ratio final:</p>' + _ratio(['INS.', 'RET.', 'ESP.', 'RV'], [['1', '4', '2', '2']])),
    (275, (395, 932, 1475, 2257),
     _tabla(['Fase I', 'Insp.', 'Ret.', 'Esp.', 'RV'], [['Apartado "B"', '1', '', '1', ''], ['Apartado "C"', '1', '', '2', '']])
     + _tabla(['Fase II', 'Insp.', 'Ret.', 'Esp.', 'RV'], [['Apartado "A"', '1', '2', '2', ''], ['Apartado "B"', '1', '3', '2', ''], ['Apartado "B"', '1', '4', '2', '']])
     + _tabla(['Fase III', 'Insp.', 'Ret.', 'Esp.', 'RV'], [['Apartado "A"', '1', '4', '2', '1'], ['Apartado "B"', '1', '4', '2', '2']])),
]
