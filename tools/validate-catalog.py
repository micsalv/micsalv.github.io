"""SALVEMINI / LAB — validatore CLI MS-01."""
from catalog_model import catalog

if __name__ == '__main__':
    try:
        data = catalog()
        print(f'Catalogo valido: {len(data["risorse"])} risorse.')
    except (ValueError, OSError, TypeError, KeyError) as error:
        raise SystemExit(f'ERRORE: {error}') from error
