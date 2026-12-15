# Copyright (C) 2026 jesusFernandezGomez y colaboradores
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Listas de nombres y apellidos frecuentes en España (fuente orientativa: INE).
Se usan para detectar nombres de persona sin necesidad de conexión a Internet."""

NOMBRES = """
antonio jose manuel francisco david juan javier daniel carlos jesus alejandro miguel rafael
pedro pablo angel sergio fernando jorge luis alberto alvaro adrian diego raul enrique ramon
vicente ivan ruben oscar andres joaquin santiago eduardo victor roberto jaime mario ignacio
marcos alfonso salvador ricardo emilio julio guillermo gabriel julian tomas agustin gonzalo
felix hugo marc nicolas cristian martin samuel aitor ismael josep jordi xavier joan iker
unai mikel asier gorka borja rodrigo lucas mateo leo izan hector arturo esteban gregorio
domingo lorenzo cesar sebastian benito mariano gerardo gustavo felipe marcelino teodoro
maria carmen josefa isabel ana dolores pilar teresa rosa cristina angela antonia francisca
laura marta elena lucia mercedes manuela concepcion raquel sara rosario paula juana beatriz
encarnacion silvia julia patricia montserrat irene nuria monica rocio andrea alicia sonia
sandra marina susana yolanda margarita natalia inmaculada eva claudia esther noelia veronica
carolina angeles amparo nerea sofia alba carla lorena miriam victoria emilia ines luisa
gloria eugenia lidia celia olga aurora consuelo alejandra milagros marisol begoña ainhoa
iratxe leire maite estibaliz anna laia nuria judith clara martina valeria daniela jimena
ainara noa vega chloe lola carlota adriana diana rebeca vanessa tamara jessica estefania
gemma alexandra fatima rosana virginia catalina asuncion remedios trinidad soledad visitacion
mari maribel marisa mamen pepe paco manolo lola charo nacho chema josemi
""".split()

APELLIDOS = """
garcia rodriguez gonzalez fernandez lopez martinez sanchez perez gomez martin jimenez ruiz
hernandez diaz moreno muñoz alvarez romero alonso gutierrez navarro torres dominguez vazquez
ramos gil ramirez serrano blanco molina morales suarez ortega delgado castro ortiz rubio marin
sanz nuñez iglesias medina garrido cortes castillo santos lozano guerrero cano prieto mendez
cruz calvo gallego herrera marquez leon peña flores cabrera campos vega fuentes carrasco diez
caballero reyes nieto aguilar pascual santana herrero montero lorenzo hidalgo gimenez ibañez
ferrer duran santiago benitez vicente mora arias vargas carmona crespo roman pastor soto saez
velasco moya soler parra esteban bravo gallardo rojas pardo merino franco espinosa izquierdo
lara rivas silva rivera casado arroyo redondo camacho rey vera otero luque galan montes rios
sierra segura carrillo marcos marti soriano mendoza robles bernal vidal exposito aranda
""".split()

# Nombres frecuentes en Cataluña, Galicia, País Vasco y países de habla inglesa
NOMBRES += """
jordi josep joan pere pau arnau oriol marc pol biel roger xavier ferran albert lluis quim jaume enric
montserrat nuria merce mireia laia marta anna nuria roser carme meritxell aina berta clara gemma neus rosa
xose xoan xurxo iago brais breixo uxio martino anxo roi antia uxia sabela iria noa olalla xiana iolanda
carme maruxa pilar ines alba lucia
inaki inigo aitor gorka unai mikel jon ander eneko asier iker josu koldo xabier imanol julen oier ibai
ane nerea itziar ainhoa izaro maialen oihane garazi leire amaia uxue haizea irati edurne arantxa
james john robert michael william richard thomas charles christopher daniel matthew anthony mark paul
steven andrew kevin brian george edward joshua peter henry jack harry oliver charlie
mary patricia jennifer linda elizabeth barbara susan jessica sarah karen lisa nancy betty emily emma
olivia sophia amelia charlotte grace lucy hannah chloe megan rachel rebecca helen jane anne
""".split()

APELLIDOS += """
puig vila serra ferrer pujol roca font mas bosch sala coll prat riera casas camps valls pons costa torrent
masso planas sole badia closa farre guell rovira vidal sabater
lema varela pazos souto barreiro seoane castineira freire figueiras bouzas outeiro carballo pereira
fernandes rodrigues novo vazquez lorenzo louzao
etxeberria echeverria agirre aguirre goikoetxea urrutia zubizarreta garmendia arrieta mendizabal larranaga
elizondo otxoa bilbao iturbe etxebarria arana uriarte zabala goni olano aranburu
smith johnson williams brown jones miller davis wilson taylor anderson thomas jackson white harris
thompson moore clark lewis walker hall young king wright scott green baker adams hill campbell
roberts evans turner phillips parker edwards collins stewart morris murphy cook rogers
""".split()

TITULOS = (r"(?:D\.ª|Dña\.?|Dª\.?|D\.|Don|Doña|Dona|Sr\.ª|Sr\.|Sra\.|Srta\.|Sres\.|Señor|Señora|Senyor|Senyora|"
           r"Dr\.|Dra\.|Doctor|Doctora|Ilmo\.|Ilma\.|Prof\.|Mr\.?|Mrs\.?|Ms\.?|Miss|Sir|Jn\.|And\.)")

NOMBRES += """
kepa miren josune arkaitz igor ekaitz nekane idoia arantza karmele iratxe zuriñe alazne aintzane
ainara olatz nahia lur aiur beñat xabat aimar markel urko peio patxi joseba jokin iñigo txema
gaizka endika ibon igone itsaso izaskun josune maite saioa udane yerai
""".split()

APELLIDOS += """
zabaleta arregi arregui ibarra lizarraga egaña azkue unzueta beitia urkiola aranzabal ezeiza olaizola
iriarte uribe zubiri arrizabalaga mugica mujika gorostiaga basterretxea ormaetxea lasa larrea iraola
etxeverria etxegarai arteaga altuna aldekoa amenabar ugarte urkijo zuloaga
mosquera lourido fraga mariño rivas rial vilar soto cotelo sanmartin porto ferreiro
""".split()
