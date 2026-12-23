# Diagramme de cas d'utilisation

Le diagramme de cas d'utilisation modélise les besoins des utilisateurs et les grandes fonctionnalités du système, vues de l'extérieur. Il répond à la question « à quoi sert le système ? ».

## Acteurs et cas d'utilisation

Un acteur est un utilisateur externe au système : une personne, du matériel ou un autre système. Chaque acteur porte un nom. Un acteur sans nom ou en double est une erreur de modèle.

Un cas d'utilisation est une fonctionnalité visible de l'extérieur. Son nom est une phrase qui commence par un verbe à l'infinitif : « Retirer de l'argent », « Consulter le solde », « Vérifier la carte ». Un cas d'utilisation sans nom ou en double est une erreur. Un nom qui ne commence pas par un verbe à l'infinitif (par exemple « Retrait d'argent ») est signalé par un avertissement.

La frontière du système est le rectangle qui contient les cas d'utilisation ; son nom est le nom du système. Le système lui-même n'est pas un acteur.

## Associations et relations

Une association (ou relation de communication) relie un acteur à un cas d'utilisation : un trait. Chaque bout doit exister dans le diagramme.

Une association relie un acteur à un cas d'utilisation par un trait plein, sans flèche. Elle est aussi appelée relation de communication. Elle peut porter le stéréotype facultatif « communicate » (écrit « <<communicate>> » dans le diagramme). Deux acteurs ne sont jamais reliés par une association : seule une généralisation le permet. Deux cas d'utilisation ne sont pas reliés par une association non plus.

Une relation d'inclusion (« include ») va d'un cas de base vers un cas inclus : « Retirer de l'argent » inclut « Vérifier la carte ». Une relation d'extension (« extend ») va du cas optionnel qui étend vers le cas de base étendu : « Consulter le solde » étend « Retirer de l'argent ». Une généralisation relie deux acteurs ou deux cas ; elle dit « est une sorte de », du plus spécialisé vers le plus général, par exemple « Client de la banque » généralise « Client ». Une généralisation ne doit pas former de cycle.

Un acteur ou un cas d'utilisation isolé (aucun lien) reçoit un avertissement : il ne sert à rien dans le diagramme ou il manque une association.
