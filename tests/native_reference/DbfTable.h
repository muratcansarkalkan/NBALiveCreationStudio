#pragma once
#include <QString>
#include <QStringList>
#include <QVector>
#include <QHash>
#include <QByteArray>
#include <QVariant>

struct DbfField {
    QString name;
    char type{'C'};
    int length{0};
    int decimals{0};
    int offset{0};
};

class DbfTable {
public:
    bool load(const QString &path, QString *error = nullptr);
    QString value(int row, const QString &field) const;
    QVariant typedValue(int row, const QString &field) const;
    bool setValue(int row, const QString &field, const QVariant &value, QString *error = nullptr);
    QByteArray rawValue(int row, const QString &field) const;
    int fieldIndex(const QString &name) const;
    const DbfField *field(const QString &name) const;
    bool hasField(const QString &name) const { return fieldIndex(name) >= 0; }
    int rowCount() const { return m_rows.size(); }
    int physicalRecordIndex(int row) const { return (row>=0 && row<m_recordIndices.size()) ? m_recordIndices[row] : -1; }
    const QVector<DbfField>& fields() const { return m_fields; }
    const QVector<QStringList>& rows() const { return m_rows; }
    QString path() const { return m_path; }
    bool isDirty() const { return !m_changes.isEmpty() || m_structuralDirty; }
    int changeCount() const { return m_changes.size() + (m_structuralDirty ? m_structuralDescriptions.size() : 0); }
    QStringList changeDescriptions() const;
    void revertAll();
    QByteArray renderedBytes() const;
    bool saveAs(const QString &path, QString *error = nullptr) const;
    bool saveInPlace(QString *error = nullptr);
    // Schema-based initialization: numeric 0, logical false, text/date blank.
    // No existing record is read; all values are validated before append.
    int appendDefaultRow(const QHash<QString,QVariant> &overrides = {}, QString *error = nullptr);
    int appendClonedRow(int sourceRow, const QHash<QString,QVariant> &overrides = {}, QString *error = nullptr);
private:
    QByteArray encode(const DbfField &f, const QVariant &value, QString *error) const;
    int recordStartForRow(int row) const;
    QString decode(const DbfField &f, const QByteArray &raw) const;
    QString m_path;
    QByteArray m_original;
    int m_headerLen{0};
    int m_recordLen{0};
    QVector<DbfField> m_fields;
    QVector<QStringList> m_rows;
    QVector<int> m_recordIndices;
    QHash<QString,int> m_fieldIndex;
    // key: "physicalRecord|FIELD"
    QHash<QString,QByteArray> m_changes;
    bool m_structuralDirty{false};
    QStringList m_structuralDescriptions;
};
