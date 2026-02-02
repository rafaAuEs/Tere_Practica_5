# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class LigaPartido(models.Model):
    #Nombre y descripcion del modelo
    _name = 'liga.partido'
    _description = 'Un partido de la liga'


    #Atributos del modelo


    #PARA CUANDO NO HAY UN ATRIBUTO LLAMADO NAME PARA MOSTRAR LOS Many2One en Vistas
    # https://www.odoo.com/es_ES/forum/ayuda-1/how-defined-display-name-in-custom-many2one-91657
    
   

    #Nombre del equipo que juega en casa casa
    equipo_casa = fields.Many2one(
        'liga.equipo',
        string='Equipo local',
    )
    #Goles equipo de casa
    goles_casa= fields.Integer()

    jornada = fields.Integer(string='Jornada')

    #Nombre del equipo que juega fuera
    equipo_fuera = fields.Many2one(
        'liga.equipo',
        string='Equipo visitante',
    )
    #Goles equipo de casa
    goles_fuera= fields.Integer()
    
    #Constraints de atributos
    @api.constrains('equipo_casa')
    def _check_mismo_equipo_casa(self):
        for record in self:
            if not record.equipo_casa:
                raise models.ValidationError('Debe seleccionarse un equipo local.')
            if record.equipo_casa == record.equipo_fuera:
                raise models.ValidationError('Los equipos del partido deben ser diferentes.')


     #Constraints de atributos
    @api.constrains('equipo_fuera')
    def _check_mismo_equipo_fuera(self):
        for record in self:
            if not record.equipo_fuera:
                raise models.ValidationError('Debe seleccionarse un equipo visitante.')
            if record.equipo_fuera and record.equipo_casa == record.equipo_fuera:
                raise models.ValidationError('Los equipos del partido deben ser diferentes.')




    
    '''
    Funcion para actualizar la clasificacion de los equipos, re-calculandola entera
    '''
    def actualizoRegistrosEquipo(self):
        equipos = self.env['liga.equipo'].search([])
        partidos = self.env['liga.partido'].search([])

        stats = {}
        for equipo in equipos:
            stats[equipo.id] = {
                'victorias': 0,
                'empates': 0,
                'derrotas': 0,
                'goles_a_favor': 0,
                'goles_en_contra': 0,
                'victorias_dif4': 0,
                'derrotas_dif4': 0,
            }

        for partido in partidos:
            goles_casa = partido.goles_casa or 0
            goles_fuera = partido.goles_fuera or 0
            diff = abs(goles_casa - goles_fuera)

            if partido.equipo_casa:
                casa = stats.get(partido.equipo_casa.id)
                if casa is not None:
                    casa['goles_a_favor'] += goles_casa
                    casa['goles_en_contra'] += goles_fuera

            if partido.equipo_fuera:
                fuera = stats.get(partido.equipo_fuera.id)
                if fuera is not None:
                    fuera['goles_a_favor'] += goles_fuera
                    fuera['goles_en_contra'] += goles_casa

            if goles_casa > goles_fuera:
                if partido.equipo_casa and partido.equipo_casa.id in stats:
                    stats[partido.equipo_casa.id]['victorias'] += 1
                    if diff >= 4:
                        stats[partido.equipo_casa.id]['victorias_dif4'] += 1
                if partido.equipo_fuera and partido.equipo_fuera.id in stats:
                    stats[partido.equipo_fuera.id]['derrotas'] += 1
                    if diff >= 4:
                        stats[partido.equipo_fuera.id]['derrotas_dif4'] += 1
            elif goles_casa < goles_fuera:
                if partido.equipo_fuera and partido.equipo_fuera.id in stats:
                    stats[partido.equipo_fuera.id]['victorias'] += 1
                    if diff >= 4:
                        stats[partido.equipo_fuera.id]['victorias_dif4'] += 1
                if partido.equipo_casa and partido.equipo_casa.id in stats:
                    stats[partido.equipo_casa.id]['derrotas'] += 1
                    if diff >= 4:
                        stats[partido.equipo_casa.id]['derrotas_dif4'] += 1
            else:
                if partido.equipo_casa and partido.equipo_casa.id in stats:
                    stats[partido.equipo_casa.id]['empates'] += 1
                if partido.equipo_fuera and partido.equipo_fuera.id in stats:
                    stats[partido.equipo_fuera.id]['empates'] += 1

        for equipo in equipos:
            equipo.write(stats.get(equipo.id, {
                'victorias': 0,
                'empates': 0,
                'derrotas': 0,
                'goles_a_favor': 0,
                'goles_en_contra': 0,
                'victorias_dif4': 0,
                'derrotas_dif4': 0,
            }))



    #API onchange para cuando se modifica un partido
    #Aunque onchange envia un registro, hacemos codigo para recalcular 
    #http://www.geninit.cn/developer/reference/orm.html  
    @api.onchange('equipo_casa', 'goles_casa', 'equipo_fuera', 'goles_fuera')
    def actualizar(self):
        self.actualizoRegistrosEquipo()

    def action_add_2_local(self):
        for record in self:
            record.goles_casa = (record.goles_casa or 0) + 2
        self.actualizoRegistrosEquipo()

    def action_add_2_visitante(self):
        for record in self:
            record.goles_fuera = (record.goles_fuera or 0) + 2
        self.actualizoRegistrosEquipo()
    

    #Sobrescribo el borrado (unlink)
    def unlink(self):
        #Borro el registro, que es lo que hace el metodo normalmente
        result=super(LigaPartido,self).unlink()
        #Añado que llame a actualizoRegistroEquipo()
        self.actualizoRegistrosEquipo()
        return result

    #Sobreescribo el metodo crear
    @api.model
    def create(self, values):
        #hago lo normal del metodo create
        result = super().create(values)
        #Añado esto: llamo a la funcion que actualiza la clasificacion
        self.actualizoRegistrosEquipo()
        #hago lo normal del metodo create
        return result
