from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
import pandas as pd
from datetime import datetime, timedelta
from io import BytesIO
from config import db_pool
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

data_bp = Blueprint('data', __name__, template_folder='../templates', static_folder='../static')

def excel_to_datetime(serial):
    if pd.isna(serial) or serial is None or serial is pd.NaT:
        return None
    if isinstance(serial, (datetime, pd.Timestamp)):
        return serial
    try:
        days = int(serial)
        fraction = serial - days
        return datetime(1899, 12, 30) + timedelta(days=days) + timedelta(days=fraction)
    except (ValueError, TypeError) as e:
        logger.error(f"Error en conversión de fecha: {e}, serial: {serial}")
        return None

def find_header_row(df, expected_columns):
    for i in range(20):
        try:
            row = df.iloc[i].astype(str).str.strip()
            if any(col.lower() in row.values for col in expected_columns):
                logger.debug(f"Encabezado encontrado en fila {i}: {row.tolist()}")
                return i
        except (IndexError, AttributeError) as e:
            logger.warning(f"Error al buscar encabezado en fila {i}: {e}")
    logger.warning(f"No se encontró fila de encabezados en las primeras 20 filas")
    return None

@data_bp.route('/data', methods=['GET', 'POST'])
@login_required
def data():
    user_id = current_user.id
    conn = None
    cur = None
    
    try:
        # OBTENER CONEXIÓN DENTRO DEL TRY
        conn = db_pool.getconn()
        cur = conn.cursor()

        if request.method == 'POST':
            if 'file' not in request.files:
                flash('No se seleccionó archivo', 'error')
                return redirect(request.url)
            file = request.files['file']
            if file.filename == '':
                flash('Archivo no válido', 'error')
                return redirect(request.url)
            if not file.filename.endswith('.xlsx'):
                flash('El archivo debe ser .xlsx', 'error')
                return redirect(request.url)

            try:
                with pd.ExcelFile(BytesIO(file.read())) as xls:
                    sheet_names = xls.sheet_names
                    logger.debug(f"Hojas encontradas: {sheet_names}")

                    # Procesar CLOSED POSITION HISTORY
                    closed_sheet = next((s for s in sheet_names if 'CLOSED POSITION HISTORY' in s), None)
                    if closed_sheet:
                        df_closed = pd.read_excel(xls, sheet_name=closed_sheet, header=None)
                        logger.debug(f"Filas iniciales de CLOSED POSITION HISTORY: {df_closed.head(15).to_dict()}")
                        header_row = find_header_row(df_closed, ['Position', 'Symbol', 'Type'])
                        if header_row is not None:
                            df_closed = pd.read_excel(xls, sheet_name=closed_sheet, skiprows=header_row, header=0)
                        else:
                            flash('No se detectó automáticamente el encabezado, usando fila 13 como respaldo', 'warning')
                            df_closed = pd.read_excel(xls, sheet_name=closed_sheet, skiprows=12, header=0)
                        df_closed.columns = [str(col).strip() for col in df_closed.columns]
                        logger.debug(f"Encabezados de CLOSED POSITION HISTORY: {df_closed.columns.tolist()}")
                        if 'Position' in df_closed.columns:
                            df_closed = df_closed.dropna(subset=['Position'])
                            df_closed['Open time'] = df_closed['Open time'].apply(excel_to_datetime)
                            df_closed['Close time'] = df_closed['Close time'].apply(excel_to_datetime)

                            cur.execute("SELECT MAX(close_time) FROM closed_positions WHERE user_id = %s", (user_id,))
                            max_close_time = cur.fetchone()[0] or datetime.min.replace(tzinfo=None)
                            df_closed = df_closed[df_closed['Close time'].notna() & (df_closed['Close time'] > max_close_time)]

                            for _, row in df_closed.iterrows():
                                if row['Open time'] is None or row['Close time'] is None:
                                    logger.warning(f"Ignorando fila con open_time o close_time None en posiciones cerradas: {row}")
                                    continue
                                cur.execute("""
                                    INSERT INTO closed_positions (user_id, position_id, symbol, type, volume, open_time, open_price, close_time, close_price,
                                                                  open_origin, close_origin, purchase_value, sale_value, sl, tp, margin, commission, swap, rollover, gross_pl, comment)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    ON CONFLICT (position_id, user_id) DO NOTHING
                                """, (user_id, row['Position'], row['Symbol'], row['Type'], row['Volume'], row['Open time'], row['Open price'], row['Close time'], row['Close price'],
                                      row.get('Open origin', None), row.get('Close origin', None), row.get('Purchase value', None), row.get('Sale value', None), row.get('SL', None), row.get('TP', None), row.get('Margin', None),
                                      row.get('Commission', None), row.get('Swap', None), row.get('Rollover', None), row['Gross P/L'], row.get('Comment', None)))
                        else:
                            flash('No se encontró columna "Position" en posiciones cerradas', 'error')

                    # Procesar OPEN POSITION
                    open_sheet = next((s for s in sheet_names if 'OPEN POSITION' in s), None)
                    if open_sheet:
                        df_open = pd.read_excel(xls, sheet_name=open_sheet, header=None)
                        logger.debug(f"Filas iniciales de OPEN POSITION: {df_open.head(15).to_dict()}")
                        header_row = find_header_row(df_open, ['Position', 'Symbol', 'Type'])
                        if header_row is not None:
                            df_open = pd.read_excel(xls, sheet_name=open_sheet, skiprows=header_row, header=0)
                        else:
                            flash('No se detectó automáticamente el encabezado, usando fila 11 como respaldo', 'warning')
                            df_open = pd.read_excel(xls, sheet_name=open_sheet, skiprows=10, header=0)
                        df_open.columns = [str(col).strip() for col in df_open.columns]
                        logger.debug(f"Encabezados de OPEN POSITION: {df_open.columns.tolist()}")
                        if 'Position' in df_open.columns:
                            df_open = df_open.dropna(subset=['Position'])
                            df_open['Open time'] = df_open['Open time'].apply(excel_to_datetime)

                            df_open = df_open[df_open['Open time'].notna()]  # Filtrar filas con NaT o None en Open time

                            for _, row in df_open.iterrows():
                                if row['Open time'] is None:
                                    logger.warning(f"Ignorando fila con open_time None en posiciones abiertas: {row}")
                                    continue
                                cur.execute("""
                                    INSERT INTO open_positions (user_id, position_id, symbol, type, volume, open_time, open_price, market_price, purchase_value,
                                                                sl, tp, margin, commission, swap, rollover, gross_pl, comment)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    ON CONFLICT (position_id, user_id) DO UPDATE SET
                                        symbol = EXCLUDED.symbol, type = EXCLUDED.type, volume = EXCLUDED.volume, open_time = EXCLUDED.open_time,
                                        open_price = EXCLUDED.open_price, market_price = EXCLUDED.market_price, purchase_value = EXCLUDED.purchase_value,
                                        sl = EXCLUDED.sl, tp = EXCLUDED.tp, margin = EXCLUDED.margin, commission = EXCLUDED.commission,
                                        swap = EXCLUDED.swap, rollover = EXCLUDED.rollover, gross_pl = EXCLUDED.gross_pl, comment = EXCLUDED.comment,
                                        updated_at = CURRENT_TIMESTAMP
                                """, (user_id, row['Position'], row['Symbol'], row['Type'], row['Volume'], row['Open time'], row['Open price'], row.get('Market price', None),
                                      row.get('Purchase value', None), row.get('SL', None), row.get('TP', None), row.get('Margin', None), row.get('Commission', None), row.get('Swap', None), row.get('Rollover', None), row.get('Gross P/L', None), row.get('Comment', None)))
                        else:
                            flash('No se encontró columna "Position" en posiciones abiertas', 'error')

                    # Procesar PENDING ORDERS HISTORY
                    pending_sheet = next((s for s in sheet_names if 'PENDING ORDERS HISTORY' in s.strip()), None)
                    if pending_sheet:
                        df_pending = pd.read_excel(xls, sheet_name=pending_sheet, header=None)
                        logger.debug(f"Filas iniciales de PENDING ORDERS HISTORY: {df_pending.head(15).to_dict()}")
                        header_row = find_header_row(df_pending, ['ID', 'Symbol', 'Price'])
                        if header_row is not None:
                            df_pending = pd.read_excel(xls, sheet_name=pending_sheet, skiprows=header_row, header=0)
                        else:
                            flash('No se detectó automáticamente el encabezado, usando fila 11 como respaldo', 'warning')
                            df_pending = pd.read_excel(xls, sheet_name=pending_sheet, skiprows=10, header=0)
                        df_pending.columns = [str(col).strip() for col in df_pending.columns]
                        logger.debug(f"Encabezados de PENDING ORDERS HISTORY: {df_pending.columns.tolist()}")
                        if 'ID' in df_pending.columns:
                            df_pending = df_pending.dropna(subset=['ID'])
                            df_pending['Open time'] = df_pending['Open time'].apply(excel_to_datetime)

                            df_pending = df_pending[df_pending['Open time'].notna()]  # Filtrar filas con NaT o None en Open time

                            for _, row in df_pending.iterrows():
                                if row['Open time'] is None:
                                    logger.warning(f"Ignorando fila con open_time None en órdenes pendientes: {row}")
                                    continue
                                cur.execute("""
                                    INSERT INTO pending_orders (user_id, order_id, symbol, purchase_value, nominal_value, price, margin, type, order_side, sl, tp, open_time)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    ON CONFLICT (order_id, user_id) DO UPDATE SET
                                        symbol = EXCLUDED.symbol, purchase_value = EXCLUDED.purchase_value, nominal_value = EXCLUDED.nominal_value,
                                        price = EXCLUDED.price, margin = EXCLUDED.margin, type = EXCLUDED.type, order_side = EXCLUDED.order_side,
                                        sl = EXCLUDED.sl, tp = EXCLUDED.tp, open_time = EXCLUDED.open_time
                                """, (user_id, row['ID'], row['Symbol'], row.get('Purchase value', None), row.get('Nominal Value', None), row['Price'], row.get('Margin', None), row['Type'], row.get('side', None),
                                      row.get('SL', None), row.get('TP', None), row['Open time']))
                        else:
                            flash('No se encontró columna "ID" en órdenes pendientes', 'error')

                    # Procesar CASH OPERATION HISTORY
                    cash_sheet = next((s for s in sheet_names if 'CASH OPERATION HISTORY' in s), None)
                    if cash_sheet:
                        df_cash = pd.read_excel(xls, sheet_name=cash_sheet, header=None)
                        logger.debug(f"Filas iniciales de CASH OPERATION HISTORY: {df_cash.head(15).to_dict()}")
                        header_row = find_header_row(df_cash, ['ID', 'Type', 'Time'])
                        if header_row is not None:
                            df_cash = pd.read_excel(xls, sheet_name=cash_sheet, skiprows=header_row, header=0)
                        else:
                            flash('No se detectó automáticamente el encabezado, usando fila 11 como respaldo', 'warning')
                            df_cash = pd.read_excel(xls, sheet_name=cash_sheet, skiprows=10, header=0)
                        df_cash.columns = [str(col).strip() for col in df_cash.columns]
                        logger.debug(f"Encabezados de CASH OPERATION HISTORY: {df_cash.columns.tolist()}")
                        if 'ID' in df_cash.columns:
                            df_cash = df_cash.dropna(subset=['ID'])
                            df_cash['Time'] = df_cash['Time'].apply(excel_to_datetime)

                            cur.execute("SELECT MAX(time) FROM cash_operations WHERE user_id = %s", (user_id,))
                            max_time = cur.fetchone()[0] or datetime.min.replace(tzinfo=None)
                            df_cash = df_cash[df_cash['Time'].notna() & (df_cash['Time'] > max_time)]

                            for _, row in df_cash.iterrows():
                                if row['Time'] is None:
                                    logger.warning(f"Ignorando fila con time None en operaciones de efectivo: {row}")
                                    continue
                                cur.execute("""
                                    INSERT INTO cash_operations (user_id, operation_id, type, time, comment, symbol, amount)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                                    ON CONFLICT (operation_id, user_id) DO NOTHING
                                """, (user_id, row['ID'], row['Type'], row['Time'], row.get('Comment', None), row.get('Symbol', None), row['Amount']))
                        else:
                            flash('No se encontró columna "ID" en operaciones de efectivo', 'error')

                conn.commit()
                flash('Datos actualizados correctamente', 'success')
            except Exception as e:
                conn.rollback()
                flash(f'Error al procesar el archivo: {str(e)}', 'error')
                logger.error(f"Error general al procesar XLSX: {str(e)}")

        # CÓDIGO GET - Obtener datos para mostrar
        cur.execute("SELECT * FROM closed_positions WHERE user_id = %s ORDER BY close_time DESC LIMIT 10", (user_id,))
        closed_positions = cur.fetchall()
        closed_columns = [desc[0] for desc in cur.description]
        logger.debug(f"Posiciones cerradas recuperadas: {len(closed_positions)} filas")

        cur.execute("SELECT * FROM open_positions WHERE user_id = %s ORDER BY open_time DESC LIMIT 10", (user_id,))
        open_positions = cur.fetchall()
        open_columns = [desc[0] for desc in cur.description]
        logger.debug(f"Posiciones abiertas recuperadas: {len(open_positions)} filas")

        cur.execute("SELECT * FROM pending_orders WHERE user_id = %s ORDER BY open_time DESC LIMIT 10", (user_id,))
        pending_orders = cur.fetchall()
        pending_columns = [desc[0] for desc in cur.description]
        logger.debug(f"Órdenes pendientes recuperadas: {len(pending_orders)} filas")

        cur.execute("SELECT * FROM cash_operations WHERE user_id = %s ORDER BY time DESC LIMIT 10", (user_id,))
        cash_operations = cur.fetchall()
        cash_columns = [desc[0] for desc in cur.description]
        logger.debug(f"Operaciones de efectivo recuperadas: {len(cash_operations)} filas")

    except Exception as e:
        flash(f'Error al cargar datos: {str(e)}', 'error')
        logger.error(f"Error al cargar datos de la base de datos: {str(e)}")
        closed_positions = open_positions = pending_orders = cash_operations = []
        closed_columns = open_columns = pending_columns = cash_columns = []
        
    finally:
        # ✅ SIEMPRE LIBERAR RECURSOS
        if cur:
            cur.close()
        if conn:
            db_pool.putconn(conn)

    return render_template('data.html',
                           closed_positions=closed_positions, closed_columns=closed_columns,
                           open_positions=open_positions, open_columns=open_columns,
                           pending_orders=pending_orders, pending_columns=pending_columns,
                           cash_operations=cash_operations, cash_columns=cash_columns)