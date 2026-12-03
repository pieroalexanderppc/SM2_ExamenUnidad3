import 'package:cloud_firestore/cloud_firestore.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:proyecto_moviles2_grupo03/models/ciclo.dart';
import 'package:proyecto_moviles2_grupo03/models/componente_evaluacion.dart';
import 'package:proyecto_moviles2_grupo03/models/nota.dart';
import 'package:proyecto_moviles2_grupo03/models/tipo_evaluacion.dart';
import 'package:proyecto_moviles2_grupo03/models/unidad.dart';
import 'package:proyecto_moviles2_grupo03/utils/validators.dart';

void main() {
  group('Validators', () {
    test('email rechaza vacío, nulo y formato inválido, acepta válido', () {
      expect(Validators.email(null), 'El correo es requerido');
      expect(Validators.email('   '), 'El correo es requerido');
      expect(
        Validators.email('usuario-sin-arroba'),
        'Ingresa un correo válido, ej. nombre@universidad.edu.pe',
      );
      expect(Validators.email('estudiante@upt.edu.pe'), isNull);
    });

    test('password exige al menos 6 caracteres para iniciar sesión', () {
      expect(Validators.password(null), 'La contraseña es requerida');
      expect(Validators.password('   '), 'La contraseña es requerida');
      expect(
        Validators.password('12345'),
        'La contraseña debe tener al menos 6 caracteres',
      );
      expect(Validators.password('123456'), isNull);
    });

    test('passwordRegistro exige al menos 8 caracteres', () {
      expect(Validators.passwordRegistro(null), 'La contraseña es requerida');
      expect(Validators.passwordRegistro(''), 'La contraseña es requerida');
      expect(
        Validators.passwordRegistro('1234567'),
        'Usa al menos 8 caracteres',
      );
      expect(Validators.passwordRegistro('ClaveSegura1'), isNull);
    });

    test('confirmarPassword valida que no esté vacía y coincida', () {
      expect(
        Validators.confirmarPassword(null, 'Clave123'),
        'Repite tu contraseña',
      );
      expect(
        Validators.confirmarPassword('', 'Clave123'),
        'Repite tu contraseña',
      );
      expect(
        Validators.confirmarPassword('Otra1234', 'Clave123'),
        'Las contraseñas no coinciden',
      );
      expect(Validators.confirmarPassword('Clave123', 'Clave123'), isNull);
    });
  });

  group('Entidades de dominio - serialización toMap y fromMap', () {
    test('Ciclo serializa y deserializa fechaInicio correctamente', () {
      final fecha = DateTime(2026, 3, 15, 8, 30);
      final ciclo = Ciclo(id: 'c1', nombre: '2026-I', fechaInicio: fecha);

      final map = ciclo.toMap();
      expect(map['nombre'], '2026-I');
      expect(map['fechaInicio'], fecha.toIso8601String());

      final reconstruido = Ciclo.fromMap('c1', map);
      expect(reconstruido.id, 'c1');
      expect(reconstruido.nombre, '2026-I');
      expect(reconstruido.fechaInicio, fecha);

      final conDefaults = Ciclo.fromMap('c2', {'fechaInicio': 123});
      expect(conDefaults.id, 'c2');
      expect(conDefaults.nombre, '');
      expect(conDefaults.fechaInicio, isA<DateTime>());
    });

    test('Unidad serializa y deserializa porcentaje numérico', () {
      final unidad = Unidad(
        id: 'u1',
        nombre: 'Unidad I',
        cursoId: 'cur1',
        porcentaje: 30.0,
      );

      final map = unidad.toMap();
      expect(map, {'nombre': 'Unidad I', 'cursoId': 'cur1', 'porcentaje': 30.0});

      final reconstruida = Unidad.fromMap('u1', {'nombre': 'Unidad I', 'cursoId': 'cur1', 'porcentaje': 30});
      expect(reconstruida.id, 'u1');
      expect(reconstruida.nombre, 'Unidad I');
      expect(reconstruida.cursoId, 'cur1');
      expect(reconstruida.porcentaje, 30.0);
    });

    test('TipoEvaluacion serializa y deserializa correctamente', () {
      final tipo = TipoEvaluacion(id: 't1', nombre: 'Examen', porcentaje: 40.0);
      expect(tipo.toMap(), {'nombre': 'Examen', 'porcentaje': 40.0});

      final desdeMap = TipoEvaluacion.fromMap('t1', {'nombre': 'Examen', 'porcentaje': 40});
      expect(desdeMap.id, 't1');
      expect(desdeMap.nombre, 'Examen');
      expect(desdeMap.porcentaje, 40.0);
    });

    test('Nota serializa y deserializa con y sin fecha', () {
      final fecha = DateTime(2026, 6, 10, 12, 0);
      final notaConFecha = Nota(
        id: 'n1',
        valor: 16.5,
        nombre: 'Lab 1',
        fecha: fecha,
        tipoEvaluacionId: 't1',
      );
      final map = notaConFecha.toMap();
      expect(map['valor'], 16.5);
      expect(map['nombre'], 'Lab 1');
      expect(map['fecha'], isA<Timestamp>());
      expect(map['tipoEvaluacionId'], 't1');

      final reconstruida = Nota.fromMap('n1', map);
      expect(reconstruida.id, 'n1');
      expect(reconstruida.valor, 16.5);
      expect(reconstruida.nombre, 'Lab 1');
      expect(reconstruida.fecha, fecha);
      expect(reconstruida.tipoEvaluacionId, 't1');

      final notaSinFecha = Nota(id: 'n2', valor: 12.0, tipoEvaluacionId: 't2');
      expect(notaSinFecha.toMap()['fecha'], isNull);
    });

    test('ComponenteEvaluacion soporta copyWith, toMap y fromMap', () {
      const comp = ComponenteEvaluacion(
        id: 'cmp1',
        nombre: 'Parcial',
        nota: 15.0,
        peso: 50.0,
      );
      final copia = comp.copyWith(nota: 18.0);
      expect(copia.id, 'cmp1');
      expect(copia.nombre, 'Parcial');
      expect(copia.nota, 18.0);
      expect(copia.peso, 50.0);

      final map = copia.toMap();
      expect(map, {'id': 'cmp1', 'nombre': 'Parcial', 'nota': 18.0, 'peso': 50.0});

      final reconstruido = ComponenteEvaluacion.fromMap(map);
      expect(reconstruido.id, 'cmp1');
      expect(reconstruido.nombre, 'Parcial');
      expect(reconstruido.nota, 18.0);
      expect(reconstruido.peso, 50.0);
    });
  });
}
