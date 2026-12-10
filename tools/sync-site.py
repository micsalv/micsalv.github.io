"""SALVEMINI / LAB — sincronizzazione locale MS-01."""
import argparse
from site_builder import synchronize

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Sincronizza i blocchi generati')
    parser.add_argument('--check',action='store_true',help='Verifica senza scrivere')
    args=parser.parse_args()
    try:
        count=synchronize(args.check)
        print(f'Sincronizzazione: {count} file modificati.' if not args.check else 'Nessuna divergenza.')
    except (ValueError,OSError,TypeError,KeyError) as error:
        raise SystemExit(f'ERRORE: {error}') from error
