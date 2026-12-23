# Présence Bluetooth locale

Cette intégration permet de suivre des appareils Bluetooth dans Home Assistant. Activez d’abord l’intégration Bluetooth. Le suivi utilise les annonces BLE reçues localement et une adresse MAC stable par balise. Aucun compte externe requis. Le suivi indique si le porte-clés est à portée. Une pile vide ou une pièce mal couverte peut donner le même résultat qu’un départ.

## Installation avec HACS ou le Marketplace

[![Ajouter à Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Hydci&repository=presence-bluetooth-locale&category=integration)

1. Ouvrir le lien et accepter l’ajout du dépôt personnalisé comme **Intégration**. Si nécessaire, connecter GitHub dans Home Assistant.
2. Choisir **Télécharger** ou **Installer**, puis redémarrer Home Assistant.
3. Pour une première installation, ouvrir **Paramètres → Appareils et services → Ajouter une intégration** et chercher **Présence Bluetooth locale**.

Si le lien ne fonctionne pas, ajouter manuellement le dépôt `https://github.com/Hydci/presence-bluetooth-locale` dans le Marketplace ou dans les dépôts personnalisés de HACS.

### Passage depuis une installation manuelle du même domaine

Faire une sauvegarde de Home Assistant. Conserver les entrées des balises et leurs associations aux personnes. Installer le dépôt par le gestionnaire en gardant le domaine `presence_bluetooth_locale`. Après redémarrage, vérifier les entités existantes et la présence du dépôt dans les intégrations téléchargées. Si le gestionnaire refuse le dossier existant, déplacer uniquement le dossier de code hors de `custom_components` après sauvegarde, puis installer le dépôt avant de redémarrer.

Les mises à jour proposées apparaissent dans **Paramètres → Mises à jour**. Les appliquer depuis Home Assistant et redémarrer si demandé.

## Nouveautés de la version 0.2.1

Le formulaire d’ajout utilise un champ de texte simple et vérifie le nom après la saisie. Cette correction résout l’erreur 500 rencontrée avec la version 0.2.0. Pour mettre à jour depuis la 0.2.0, remplacer le contenu du dossier de l’intégration et redémarrer Home Assistant. Les réglages de présence restent identiques.

## Passage depuis la version 0.1.0

Le domaine a changé. Garder la version précédente en service pendant les essais. Recréer chaque balise avec son adresse MAC stable et un nouveau nom, par exemple **Balise clés**. Les adresses privées tournantes ne sont pas prises en charge. La fréquence de lecture du cache reste fixée à 5 secondes. La valeur par défaut du délai d’absence reste à 60 secondes.

Une fois la détection vérifiée, remplacer l’ancien suivi dans chaque profil de personne et vérifier les automatisations qui utilisent directement les anciens identifiants. Supprimer ensuite les anciennes entrées depuis l’interface avant de retirer l’ancien dossier. Pour revenir en arrière, réassocier les anciennes entités avant de désinstaller cette version.

## Installation manuelle

1. Sur GitHub, choisir **Code → Download ZIP** et décompresser le fichier. Ouvrir le sous-dossier **custom_components**. Copier uniquement le dossier **presence_bluetooth_locale** avec tout son contenu dans **/config/custom_components/**. Créer le dossier custom_components si besoin. Vérifier la présence de `/config/custom_components/presence_bluetooth_locale/manifest.json`. Éviter de créer deux niveaux custom_components.
2. Redémarrer Home Assistant, puis actualiser le navigateur.
3. Dans **Paramètres → Appareils et services → Ajouter une intégration**, chercher **Présence Bluetooth locale**. Donner au test un nom distinct, par exemple **Balise clés**. Saisir l’adresse Bluetooth de la balise. Conserver 60 secondes et la protection activée pour le premier essai.
4. Laisser le suivi existant en place. Ne pas rattacher la nouvelle entité à une personne ou à une automatisation pendant les essais. Pour ajouter une autre balise, répéter l’étape 3 avec une autre adresse. Les options de chaque entrée permettent de régler le délai entre 15 et 3 600 secondes.

## Vérification dans Outils de développement → États

Chercher le nouveau device_tracker par son nom. La lecture a lieu toutes les 5 secondes. Le délai part de la dernière annonce reçue. Le signal et l’heure de dernière détection sont publiés environ une fois par minute en présence continue, ainsi qu’aux changements d’état.

- **detecte** indique que la balise a été vue récemment. Vérifier que la date avance pendant quelques minutes.
- **observation** indique le délai de démarrage ou de reprise. Si un état home ou not_home est restaurable, il est conservé pendant cette période. Sans historique restaurable, l’état peut rester inconnu jusqu’à la première observation concluante.
- **absent** indique que le délai est écoulé et que les conditions de réception sont remplies.
- **bluetooth_indisponible** indique qu’aucun scanner n’est enregistré. L’état reste inchangé.
- **reception_a_confirmer** indique que le dernier récepteur connu n’a pas entendu d’autre émission récente. Le dernier état est conservé, potentiellement sans limite. Avant la première détection, tout récepteur peut confirmer une activité. Cette vérification est un indice de fonctionnement, sans garantie de couverture. Si la balise est seule à émettre, la protection peut être désactivée dans les options, avec un risque de fausse absence si le scanner se bloque.

## Essai conseillé

1. Laisser la balise à proximité pendant cinq minutes et vérifier la stabilité du suivi.
2. Retirer la pile et noter l’heure. Avec de l’activité Bluetooth ambiante, attendre environ 60 à 65 secondes après la dernière annonce. Si le suivi reste présent, lire l’attribut suivi.
3. Remettre la pile. Vérifier le retour à home après réception de nouvelles annonces.
4. Lors du prochain redémarrage, comparer les états avant et après. L’intégration utilise la restauration d’état de Home Assistant. Elle ignore les annonces mises en cache avant son chargement. Vérifier les changements dans les événements state_changed si le suivi est exclu de l’historique.
5. Pour revenir en arrière, supprimer les entrées de Présence Bluetooth locale, retirer uniquement le dossier presence_bluetooth_locale et redémarrer.

## Validation hors de Home Assistant

Depuis la racine décompressée, exécuter `python -m unittest discover -s tests -v`. Ces tests simulent des annonces, des reprises et des coupures. Ils ne valident ni le chargement dans Home Assistant ni la réception radio réelle.
