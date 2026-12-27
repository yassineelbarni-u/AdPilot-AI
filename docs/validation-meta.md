# Validation Meta Sandbox

Validation réalisée le **27 décembre 2026** sur un compte Sandbox autorisé.

## Parcours vérifié

1. Saisir un brief fictif dans React.
2. Générer un plan en mode démonstration explicitement sans IA.
3. Modifier une variante et consulter son aperçu.
4. Préparer les brouillons locaux et vérifier les paramètres manquants.
5. Valider la création de la campagne parente via la vraie Meta Marketing API.
6. Récupérer son identifiant et relire `status=PAUSED` et `effective_status=PAUSED`.
7. Vérifier l'affichage et le rafraîchissement du statut dans l'historique.

La [vidéo](../demo/AdPilot-Demonstration.mp4) montre ce parcours. Les réponses HTTP détaillées, bases et archives de travail restent locales ; aucun jeton n'est publié.

## Correction identifiée

Meta renvoyait HTTP **400**, code **100**, sous-code **4834011**, car le paramètre `is_adset_budget_sharing_enabled` manquait. La version appelée et renvoyée par Meta était **v27.0**. Le backend envoie désormais ce paramètre à `false`.

Les refus HTTP explicites conservent leurs codes et détails, avec masquage du jeton. Les réponses incertaines ne provoquent pas de répétition automatique du POST. Une recherche paginée des campagnes existantes précède toute nouvelle création.

## Limites du résultat

Seule la campagne parente a été créée en pause. Aucun Ad Set, annonce, budget réel ou activation n'a été envoyé. Aucun résultat de diffusion n'est revendiqué. La devise du compte Sandbox est USD ; les montants DH affichés dans le brief restent des prévisions locales.

`generation_provider=demo` indique des textes produits par règles, sans modèle IA. Pour une génération réelle, il faut configurer OpenRouter avec une clé personnelle, ou disposer d'un modèle Ollama opérationnel, puis exécuter une génération réussie hors mode démo.

## Vérifications techniques

- 20 tests backend réussis avec services externes simulés.
- Build frontend réussi.
- Création Sandbox et lecture du statut via l'API réelle.
- Vérification en navigateur du parcours et de l'historique.

Référence : [Meta Marketing API — Campaign](https://developers.facebook.com/docs/marketing-api/reference/adcampaigngroup/).
