"""Catalogs of prices and APUS components loaded from Excel workbooks."""

from pathlib import Path
import unicodedata

from openpyxl import load_workbook


class CostLibrary:
	def __init__(self):
		self.database = {}
		self.apus_items = []
		self.database_path = ""
		self.apus_path = ""

	@staticmethod
	def _key(value):
		text = "" if value is None else str(value).strip().casefold()
		return "".join(
			character for character in unicodedata.normalize("NFKD", text)
			if not unicodedata.combining(character)
		)

	@staticmethod
	def _number(value, default=0.0):
		return value if isinstance(value, (int, float)) else default

	def load_database(self, workbook_path):
		path = Path(workbook_path)
		workbook = load_workbook(path, data_only=True, read_only=True)
		sheet_name = next(
			(name for name in workbook.sheetnames if "base de datos" in name.casefold()),
			None,
		)
		if not sheet_name:
			raise ValueError("No se encontro la hoja Base de Datos")

		self.database.clear()
		for row in workbook[sheet_name].iter_rows(min_row=2, values_only=True):
			description = row[1] if len(row) > 1 else None
			if not description:
				continue
			record = {
				"description": str(description).strip(),
				"type": row[2] if len(row) > 2 else "",
				"unit": row[3] if len(row) > 3 else "",
				"unit_cost": self._number(row[4] if len(row) > 4 else None),
				"provider": row[5] if len(row) > 5 else "",
			}
			self.database[self._key(description)] = record
		self.database_path = str(path)
		return len(self.database)

	def load_apus(self, workbook_path):
		path = Path(workbook_path)
		workbook = load_workbook(path, data_only=False, read_only=True)
		sheet_name = next(
			(name for name in workbook.sheetnames if "apus" in name.casefold()),
			None,
		)
		if not sheet_name:
			raise ValueError("No se encontro la hoja APUS")

		self.apus_items.clear()
		current_activity = ""
		current_group = ""
		for row in workbook[sheet_name].iter_rows(values_only=True):
			if len(row) < 14:
				continue
			group_value = row[1]
			if (
				isinstance(group_value, str)
				and group_value.strip().upper() == group_value.strip()
				and any(row[index] is not None for index in range(2, 12)) is False
			):
				current_group = group_value.strip()
				continue
			if row[1] == "Item" and row[3]:
				current_activity = str(row[3]).strip()
				continue
			description = row[3]
			if not description or not isinstance(description, str):
				continue
			if description.strip().upper() in {"TOTAL", "DESCRIPTION"}:
				continue
			self.apus_items.append({
				"group": current_group,
				"activity": current_activity,
				"description": description.strip(),
				"type": row[2] if row[2] and not str(row[2]).startswith("=") else "",
				"unit": row[4] if row[4] and not str(row[4]).startswith("=") else "",
				"quantity": self._number(row[5]),
				"unit_cost": self._number(row[6]),
			})
		self.apus_path = str(path)
		return len(self.apus_items)

	def lookup(self, description):
		return self.database.get(self._key(description))

	def find(self, text):
		key = self._key(text)
		if not key:
			return []
		return [
			record for record in self.database.values()
			if key in self._key(record["description"])
		]

	@classmethod
	def from_files(cls, apus_path=None, database_path=None):
		library = cls()
		if database_path and Path(database_path).exists():
			library.load_database(database_path)
		if apus_path and Path(apus_path).exists():
			library.load_apus(apus_path)
		return library
