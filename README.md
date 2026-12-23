# Présence Bluetooth locale

Home Assistant détecte si vos balises Bluetooth Low Energy (BLE) sont à portée et les indique comme présentes ou absentes. **Toutes les 5 secondes**, l’intégration vérifie les signaux Bluetooth reçus par Home Assistant. Le suivi fonctionne en local avec une adresse MAC fixe par balise.

## Installation via HACS

[![Ajouter à Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Hydci&repository=presence-bluetooth-locale&category=integration)

1. Cliquez sur le bouton ci-dessus et ajoutez le dépôt comme **Intégration**.
2. Installez **Présence Bluetooth locale**, puis redémarrez Home Assistant.
3. Dans **Paramètres → Appareils et services → Ajouter une intégration**, recherchez **Présence Bluetooth locale** et saisissez le nom et l’adresse MAC de votre balise.

## Installation manuelle

1. [Téléchargez le ZIP](https://github.com/Hydci/presence-bluetooth-locale/archive/refs/heads/main.zip) et décompressez-le.
2. Dans `custom_components`, copiez le dossier `presence_bluetooth_locale` dans `/config/custom_components/` sur votre installation Home Assistant.
3. Redémarrez Home Assistant, puis suivez l’étape 3 ci-dessus pour ajouter votre balise.
